import logging

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models import StudentTable
from schemas import StudentCreate, StudentResponse, StudentUpdate


logger = logging.getLogger(__name__)
app = FastAPI(title="Student API", version="1.0.0")


@app.get("/")
def home():
    return {"Application": "Student API"}


@app.post(
    "/student/{student_id}",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_student(
    student_id: int,
    student: StudentCreate,
    db: Session = Depends(get_db),
):
    if db.get(StudentTable, student_id) is not None:
        raise HTTPException(status_code=409, detail="Student already exists")

    new_student = StudentTable(id=student_id, **student.model_dump())
    try:
        db.add(new_student)
        db.commit()
        db.refresh(new_student)
    except IntegrityError as exc:
        db.rollback()
        logger.info("Student id %s already exists", student_id)
        raise HTTPException(status_code=409, detail="Student already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create student %s", student_id)
        raise HTTPException(status_code=500, detail="Failed to create student") from exc
    return new_student


@app.get("/students/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = db.get(StudentTable, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@app.get("/students", response_model=list[StudentResponse])
def get_all_students(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return (
        db.query(StudentTable)
        .order_by(StudentTable.id)
        .offset(offset)
        .limit(limit)
        .all()
    )


@app.put("/students/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: int,
    student: StudentCreate,
    db: Session = Depends(get_db),
):
    existing_student = db.get(StudentTable, student_id)
    if existing_student is None:
        raise HTTPException(status_code=404, detail="Student not found")

    for field, value in student.model_dump().items():
        setattr(existing_student, field, value)
    try:
        db.commit()
        db.refresh(existing_student)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to update student %s", student_id)
        raise HTTPException(status_code=500, detail="Failed to update student") from exc
    return existing_student


@app.patch("/students/{student_id}", response_model=StudentResponse)
def patch_student(
    student_id: int,
    student: StudentUpdate,
    db: Session = Depends(get_db),
):
    existing_student = db.get(StudentTable, student_id)
    if existing_student is None:
        raise HTTPException(status_code=404, detail="Student not found")

    changes = student.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update")
    for field, value in changes.items():
        setattr(existing_student, field, value)
    try:
        db.commit()
        db.refresh(existing_student)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to patch student %s", student_id)
        raise HTTPException(status_code=500, detail="Failed to update student") from exc
    return existing_student


@app.delete("/students/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = db.get(StudentTable, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")

    deleted_data = StudentResponse.model_validate(student).model_dump()
    try:
        db.delete(student)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to delete student %s", student_id)
        raise HTTPException(status_code=500, detail="Failed to delete student") from exc
    return {
        "status": "success",
        "message": f"Student with ID {student_id} deleted successfully!",
        "deleted_data": deleted_data,
    }
