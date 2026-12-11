from pydantic import BaseModel, ConfigDict, Field


class StudentBase(BaseModel):
    # Preserve the existing API field name for current clients.
    Name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=0, le=120)
    department: str = Field(min_length=1, max_length=100)


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    Name: str | None = Field(default=None, min_length=1, max_length=100)
    age: int | None = Field(default=None, ge=0, le=120)
    department: str | None = Field(default=None, min_length=1, max_length=100)


class StudentResponse(StudentBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
