from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import SECRET_KEY, TOKEN_EXPIRE_MINUTES
from app.errors import NotAuthenticated

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        encoded = password.encode("utf-8")
    except UnicodeEncodeError:
        return False
    if len(encoded) > 72:
        return False
    return bcrypt.checkpw(encoded, password_hash.encode("ascii"))


def create_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, ALGORITHM)


def read_token(token: str) -> int:
    """Return the user id held in a valid token."""
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise NotAuthenticated("Invalid or expired token") from None
