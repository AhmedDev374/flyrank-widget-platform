from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.service import AuthService
from app.database import get_db
from app.schemas.user import Token, UserCreate, UserLogin, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.register(email=payload.email, password=payload.password)
    return user


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.authenticate(email=payload.email, password=payload.password)
    token = service.create_token_for_user(user)
    return Token(access_token=token)
