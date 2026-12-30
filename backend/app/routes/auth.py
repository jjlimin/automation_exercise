from fastapi import APIRouter

from app.routes.dependencies import CurrentUser, Database
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserResponse)
def register(body: RegisterRequest, db: Database):
    return auth.register(db, body.email, body.password)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Database):
    return TokenResponse(access_token=auth.login(db, body.email, body.password))


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser):
    return user
