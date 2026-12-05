from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from security import create_access_token, hash_password, verify_password
from utils import RealClock, get_clock

router = APIRouter()


@router.post("/register", response_model=schemas.UserResponse, status_code=201)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = (
        db.query(models.User).filter(models.User.email == user.email).first()
    )

    if existing_user is not None:
        raise HTTPException(status_code=409, detail="Email already registered")

    # Hash password before storing it
    db_user = models.User(
        name=user.name, email=user.email, hashed_password=hash_password(user.password)
    )

    # Save the new user and reload it so the generated ID is available.
    db.add(db_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")
    db.refresh(db_user)
    return db_user


@router.post("/login", response_model=schemas.TokenResponse, status_code=200)
def login(
    user_login: schemas.UserLogin,
    db: Session = Depends(get_db),
    clock: RealClock = Depends(get_clock),
):
    user = db.query(models.User).filter(models.User.email == user_login.email).first()

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Compare the submitted password with the stored hash.
    if not verify_password(user_login.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Put the user's email in the token subject.
    token = create_access_token({"sub": user.email}, clock())
    return {"access_token": token, "token_type": "bearer"}
