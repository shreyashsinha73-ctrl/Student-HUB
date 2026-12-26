from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, computed_field

class StudentCreate(BaseModel):
    id: str = Field(..., examples=["S001"])
    name: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., gt=0, le=100)
    course: str = Field(..., min_length=2, max_length=100)
    marks: int = Field(..., ge=0, le=100)
    email: EmailStr

    @field_validator("name")
    @classmethod
    def check_name(cls, name: str) -> str:
        if not name.replace(" ", "").isalpha():
            raise ValueError("Name is invalid.")
        return name.title()

    @computed_field
    @property
    def grade(self) -> str:
        if self.marks >= 90:
            return "A+"
        elif self.marks > 80:
            return "A"
        elif self.marks > 70:
            return "B+"
        elif self.marks > 60:
            return "B"
        elif self.marks > 50:
            return "C"
        return "F"

class StudentResponse(StudentCreate):
    model_config = ConfigDict(from_attributes=True)

class StudentUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    age: int | None = Field(None, gt=0, le=100)
    course: str | None = Field(None, min_length=2, max_length=100)
    marks: int | None = Field(None, ge=0, le=100)
    email: EmailStr | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, name: str | None) -> str | None:
        if name is not None:
            if not name.replace(" ", "").isalpha():
                raise ValueError("Name is invalid.")
            return name.title()
        return name

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str