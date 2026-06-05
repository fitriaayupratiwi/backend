from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.database import SessionLocal

from app.controllers.setting_controller import (
    create_setting_controller,
    get_settings_controller,
    update_setting_controller
)

router = APIRouter()


@router.post("/settings")
def create_setting(
    confidence_threshold: float,
    cooldown_seconds: int
):
    db: Session = SessionLocal()

    return create_setting_controller(
        db,
        confidence_threshold,
        cooldown_seconds
    )


@router.get("/settings")
def get_settings():
    db: Session = SessionLocal()

    return get_settings_controller(db)


@router.put("/settings/{id_setting}")
def update_setting(
    id_setting: int,
    confidence_threshold: float,
    cooldown_seconds: int
):
    db: Session = SessionLocal()

    return update_setting_controller(
        db,
        id_setting,
        confidence_threshold,
        cooldown_seconds
    )