from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.user import User
from app.utils.security import (
    verify_password,
    hash_password
)
from app.utils.jwt_handler import create_access_token
from app.models.user import User


def login_controller(db: Session, data):

    user = db.query(User).filter(
        User.email == data.email
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Email not found"
        )

    valid = verify_password(
        data.password,
        user.password
    )

    if not valid:
        raise HTTPException(
            status_code=401,
            detail="Wrong password"
        )

   

    token = create_access_token({
    "sub": user.email,
    "user_id": user.id_user
})

    return {
        "message": "Login success",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id_user": user.id_user,
            "nama": user.nama,
            "email": user.email
        }
    }

def register_controller(db: Session, data):

    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    hashed_password = hash_password(data.password)

    new_user = User(
        nama=data.nama,
        email=data.email,
        password=hashed_password
    )

    db.add(new_user)

    db.commit()

    db.refresh(new_user)

    return {
        "message": "Register success"
    }

def google_login_controller(db: Session, data):

    # cek user berdasarkan email
    user = db.query(User).filter(
        User.email == data.email
    ).first()

    # kalau user belum ada
    if not user:

        new_user = User(
            nama=data.nama,
            email=data.email,
            password=""  # kosong karena login google
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        user = new_user

    # buat token jwt
    token = create_access_token({
        "sub": user.email,
        "user_id": user.id_user
    })

    return {
        "message": "Google login success",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id_user": user.id_user,
            "nama": user.nama,
            "email": user.email
        }
    }