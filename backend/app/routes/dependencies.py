from typing import Annotated

from fastapi import Depends, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import NotAuthenticated
from app.models import User
from app.services import auth

bearer = HTTPBearer(auto_error=False)

Database = Annotated[Session, Depends(get_db)]
# Upper limit is the largest id the database column can hold.
ItemId = Annotated[int, Path(ge=1, le=2**31 - 1)]


def get_current_user(
    db: Database,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise NotAuthenticated("Not authenticated")
    return auth.get_user_by_token(db, credentials.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]
