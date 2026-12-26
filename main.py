from fastapi import Depends, FastAPI, HTTPException, Path, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import auth

import models
import schemas
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    payload = auth.decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    username: str | None = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


@app.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(
        (models.User.username == user.username) | (models.User.email == user.email)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered",
        )
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=auth.hash_password(user.password),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.post("/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    access_token = auth.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/")
def greet():
    return {"message": "HELLO SIR"}

@app.get("/just")
def just():
    return {"message": "HELLO AGAIN"}

@app.get("/student")
def get_student_data(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)):
    students = db.query(models.Student).all()
    return {
        s.id: schemas.StudentResponse.model_validate(s).model_dump()
        for s in students
    }

@app.get("/student/{student_id}", response_model=schemas.StudentResponse)
def get_id(
    student_id: str = Path(..., description="The ID of the Student", examples=["S001"]),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=404,
            detail=f"Student with {student_id} does not exist",
        )
    return student

@app.get("/filter")
def filter_student(
    course: str | None = Query(None, description="Show students in this course only", examples=["Python"]),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if course is None:
        students = db.query(models.Student).all()
    else:
        students = db.query(models.Student).filter(models.Student.course.ilike(course)).all()

    return {
        s.id: schemas.StudentResponse.model_validate(s).model_dump()
        for s in students
    }

SORT_COLUMNS = {
    "marks": models.Student.marks,
    "age": models.Student.age,
    "name": models.Student.name,
}

@app.get("/sort", response_model=list[schemas.StudentResponse])
def sort(
    sort_by: str = Query("marks", description="Sort by marks, name or age", examples=["marks"]),
    order: str = Query("asc", description="Sort asc or desc", examples=["asc"]),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if sort_by not in SORT_COLUMNS:
        raise HTTPException(status_code=400, detail=f"Invalid parameter for sort given: {sort_by}")
    if order not in ("asc", "desc"):
        raise HTTPException(status_code=400, detail=f"Order {order} is not a valid order parameter")

    column = SORT_COLUMNS[sort_by]
    ordering = desc(column) if order == "desc" else asc(column)
    return db.query(models.Student).order_by(ordering).all()

@app.get("/paginate")
def paginate_students(
    page: int = Query(1, ge=1, description="Which page do you want?"),
    limit: int = Query(1, ge=1, description="Specify the limit."),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    total_students = db.query(models.Student).count()
    students = (
        db.query(models.Student)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "page": page,
        "limit": limit,
        "total_students": total_students,
        "students": [schemas.StudentResponse.model_validate(s) for s in students],
    }

@app.post("/create", status_code=201)
def create_student(
    student: schemas.StudentCreate, db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)):
    existing = db.query(models.Student).filter(models.Student.id == student.id).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"{student.id} already exists inside the database. Please insert with a new id",
        )
    email_exists = db.query(models.Student).filter(models.Student.email == student.email).first()
    if email_exists:
        raise HTTPException(
            status_code=400,
            detail=f"Email {student.email} is already registered.",
        )

    db_student = models.Student(**student.model_dump(exclude={"grade"}))
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return {
        "message": "Student created successfully",
        "student": schemas.StudentResponse.model_validate(db_student),
    }

@app.put("/update/{student_id}")
def update_student(
    student_update: schemas.StudentUpdate,
    student_id: str = Path(..., description="The ID of the student", examples=["S001"]),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db_student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not db_student:
        raise HTTPException(status_code=404, detail=f"Student with {student_id} not found!")

    updates = student_update.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(db_student, key, value)

    db.commit()
    db.refresh(db_student)
    return {
        "message": "Student updated successfully",
        "student": schemas.StudentResponse.model_validate(db_student),
    }

@app.delete("/delete/{student_id}")
def delete_student(
    student_id: str = Path(..., description="The ID of the student", examples=["S001"]),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db_student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not db_student:
        raise HTTPException(status_code=404, detail=f"Student with id {student_id} not found")

    db.delete(db_student)
    db.commit()
    return {"message": f"Student with the ID {student_id} has been successfully deleted."}