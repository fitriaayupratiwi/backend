from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user_schema import UserCreate
from app.utils.security import hash_password


def create_user_controller(db: Session, data: UserCreate):
    new_user = User(
        nama=data.nama,
        email=data.email,
        password=hash_password(data.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User created",
        "data": new_user
    }


def get_users_controller(db: Session):
    return db.query(User).all()


def get_user_controller(db: Session, id_user: int):
    return db.query(User).filter(User.id_user == id_user).first()


def update_user_controller(
    db: Session,
    id_user: int,
    nama: str,
    email: str
):
    user = db.query(User).filter(User.id_user == id_user).first()

    user.nama = nama
    user.email = email

    db.commit()

    return {
        "message": "User updated"
    }


def delete_user_controller(db: Session, id_user: int):
    user = db.query(User).filter(User.id_user == id_user).first()

    db.delete(user)
    db.commit()

    return {
        "message": "User deleted"
    }