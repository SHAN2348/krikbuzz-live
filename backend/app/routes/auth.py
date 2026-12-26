from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import AuthOut, LoginIn, SignupIn, UserOut
from app.security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Verified when the email is unknown, so both failures take about the same time.
DUMMY_HASH = hash_password("not-a-real-password")


def auth_response(user: User) -> AuthOut:
    return AuthOut(token=create_token(user.id), user=UserOut.model_validate(user))


@router.post("/signup", response_model=AuthOut)
def signup(body: SignupIn, db: Session = Depends(get_db)) -> AuthOut:
    user = User(
        email=body.email.lower(),
        name=body.name,
        password_hash=hash_password(body.password),
        role="fan",  # never taken from the request
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # the unique constraint also covers simultaneous signups
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return auth_response(user)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, db: Session = Depends(get_db)) -> AuthOut:
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    valid = verify_password(user.password_hash if user else DUMMY_HASH, body.password)
    if user is None or not valid:
        raise HTTPException(401, "Invalid email or password")
    return auth_response(user)
