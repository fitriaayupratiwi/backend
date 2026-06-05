from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

# Gunakan get_db yang sudah kita perbaiki agar koneksi database aman
from app.database import get_db

from app.controllers.event_controller import (
    create_event_controller,
    get_events_controller,
    get_event_controller,
    update_event_controller,
    delete_event_controller
)

router = APIRouter(
    prefix="/events",
    tags=["Events"]
)

# ========================================================
# PYDANTIC SCHEMA (Untuk Menangkap JSON Body dari Skrip AI)
# ========================================================

class EventCreateSchema(BaseModel):
    id_camera: int
    jenis_event: str
    deskripsi: str
    confidence: float


# ========================================================
# ROUTES
# ========================================================

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreateSchema,
    db: Session = Depends(get_db)
):
    return await create_event_controller(
    db,
    id_camera=payload.id_camera,
    jenis_event=payload.jenis_event,
    deskripsi=payload.deskripsi,
    confidence=payload.confidence
)


@router.get("", status_code=status.HTTP_200_OK)
def get_events(db: Session = Depends(get_db)):
    return get_events_controller(db)


@router.get("/{id_event}", status_code=status.HTTP_200_OK)
def get_event(id_event: int, db: Session = Depends(get_db)):
    return get_event_controller(db, id_event)


@router.put("/{id_event}", status_code=status.HTTP_200_OK)
def update_event(
    id_event: int, 
    status_event: str, # Diubah namanya agar tidak bentrok dengan keyword status fastapi
    db: Session = Depends(get_db)
):
    return update_event_controller(db, id_event, status_event)


@router.delete("/{id_event}", status_code=status.HTTP_200_OK)
def delete_event(id_event: int, db: Session = Depends(get_db)):
    return delete_event_controller(db, id_event)