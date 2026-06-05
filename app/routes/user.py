from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.database import SessionLocal

from app.schemas.user_schema import UserCreate

from app.controllers.user_controller import (
    create_user_controller,
    get_users_controller,
    get_user_controller,
    update_user_controller,
    delete_user_controller
)

router = APIRouter()


@router.post("/users")
def create_user(data: UserCreate):
    db: Session = SessionLocal()

    return create_user_controller(
        db,
        data
    )


@router.get("/users")
def get_users():
    db: Session = SessionLocal()

    return get_users_controller(db)


@router.get("/users/{id_user}")
def get_user(id_user: int):
    db: Session = SessionLocal()

    return get_user_controller(db, id_user)


@router.put("/users/{id_user}")
def update_user(
    id_user: int,
    nama: str,
    email: str
):
    db: Session = SessionLocal()

    return update_user_controller(
        db,
        id_user,
        nama,
        email
    )


@router.delete("/users/{id_user}")
def delete_user(id_user: int):
    db: Session = SessionLocal()

    return delete_user_controller(db, id_user)