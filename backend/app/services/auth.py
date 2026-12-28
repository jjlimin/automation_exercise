from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflict, NotAuthenticated
from app.models import User
from app.security import create_token, hash_password, read_token, verify_password


def register(db: Session, email: str, password: str) -> User:
    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Email is already registered") from None
    return user


def login(db: Session, email: str, password: str) -> str:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.password_hash):
        raise NotAuthenticated("Wrong email or password")
    return create_token(user.id)


def get_user_by_token(db: Session, token: str) -> User:
    user = db.get(User, read_token(token))
    if user is None:
        raise NotAuthenticated("Invalid or expired token")
    return user
