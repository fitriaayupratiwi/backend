from sqlalchemy.orm import Session
from app.models.setting import Setting


def create_setting_controller(
    db: Session,
    confidence_threshold: float,
    cooldown_seconds: int
):
    new_setting = Setting(
        confidence_threshold=confidence_threshold,
        cooldown_seconds=cooldown_seconds
    )

    db.add(new_setting)
    db.commit()
    db.refresh(new_setting)

    return {
        "message": "Setting created",
        "data": new_setting
    }


def get_settings_controller(db: Session):
    return db.query(Setting).all()


def update_setting_controller(
    db: Session,
    id_setting: int,
    confidence_threshold: float,
    cooldown_seconds: int
):
    setting = db.query(Setting).filter(
        Setting.id_setting == id_setting
    ).first()

    setting.confidence_threshold = confidence_threshold
    setting.cooldown_seconds = cooldown_seconds

    db.commit()

    return {
        "message": "Setting updated"
    }