from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.schemas.auth_schema import LoginSchema
from app.schemas.auth_schema import RegisterSchema
from app.schemas.auth_schema import GoogleLoginSchema
from app.controllers.auth_controller import login_controller
from app.controllers.auth_controller import register_controller
from app.controllers.auth_controller import  google_login_controller
router = APIRouter()

@router.post("/register")
def register(data: RegisterSchema):
    db: Session = SessionLocal()

    return register_controller(db, data)

@router.post("/login")
def login(data: LoginSchema):
    db: Session = SessionLocal()

    return login_controller(db, data)

@router.post("/google-login")
def google_login(data: GoogleLoginSchema):

    db: Session = SessionLocal()

    return google_login_controller(db, data)