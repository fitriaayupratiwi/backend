from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.database import SessionLocal

from app.controllers.snapshot_controller import (
    create_snapshot_controller,
    get_snapshots_controller,
    get_snapshot_controller,
    delete_snapshot_controller
)

router = APIRouter()


@router.post("/snapshots")
def create_snapshot(
    id_event: int,
    image_url: str
):
    db: Session = SessionLocal()

    return create_snapshot_controller(
        db,
        id_event,
        image_url
    )


@router.get("/snapshots")
def get_snapshots():
    db: Session = SessionLocal()

    return get_snapshots_controller(db)


@router.get("/snapshots/{id_snapshot}")
def get_snapshot(id_snapshot: int):
    db: Session = SessionLocal()

    return get_snapshot_controller(
        db,
        id_snapshot
    )


@router.delete("/snapshots/{id_snapshot}")
def delete_snapshot(id_snapshot: int):
    db: Session = SessionLocal()

    return delete_snapshot_controller(
        db,
        id_snapshot
    )