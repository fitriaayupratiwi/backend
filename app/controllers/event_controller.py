from sqlalchemy.orm import Session
from app.models.event import Event
from app.websocket.socket_manager import manager
from datetime import datetime
from app.models.camera import Camera

# ========================================================
# CREATE EVENT (Disinkronkan dengan skrip AI & WebSocket Frontend)
# ========================================================
# async def create_event_controller(
#     db: Session,
#     id_camera: int,
#     jenis_event: str,
#     deskripsi: str,
#     confidence: float
# ):
#     try:
#         new_event = Event(
#             id_camera=id_camera,
#             jenis_event=jenis_event,
#             deskripsi=deskripsi,
#             confidence=confidence,
#             status="baru"
#         )

#         db.add(new_event)

#         print("[DB] Sebelum commit")

#         db.commit()

#         print("[DB] Setelah commit")

#         db.refresh(new_event)

#         print(f"[DB] Event berhasil dibuat. ID = {new_event.id_event}")

#         await manager.broadcast({
#             "id_event": new_event.id_event,
#             "id_camera": new_event.id_camera,
#             "jenis_event": new_event.jenis_event,
#             "type": new_event.jenis_event,
#             "deskripsi": new_event.deskripsi,
#             "confidence": new_event.confidence,
#             "waktu_event": (
#                 new_event.waktu_event.isoformat()
#                 if new_event.waktu_event
#                 else datetime.now().isoformat()
#             ),
#             "status": new_event.status
#         })

#         return {
#             "message": "Event created",
#             "data": new_event
#         }

#     except Exception as e:
#         db.rollback()
#         print("========== DATABASE ERROR ==========")
#         print(str(e))
#         print("====================================")
#         raise e
async def create_event_controller(
    db: Session,
    id_camera: int,
    jenis_event: str,
    deskripsi: str,
    confidence: float
):
    camera = db.query(Camera).filter(Camera.id_camera == id_camera).first()

    if not camera:
        raise Exception(f"Camera id {id_camera} tidak ditemukan")

    new_event = Event(
        id_camera=id_camera,
        jenis_event=jenis_event,
        deskripsi=deskripsi,
        confidence=confidence,
        status="baru"
    )

    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    await manager.broadcast({
        "id_event": new_event.id_event,
        "id_camera": new_event.id_camera,
        "jenis_event": new_event.jenis_event,
        "type": new_event.jenis_event,
        "deskripsi": new_event.deskripsi,
        "confidence": new_event.confidence,
        "waktu_event": new_event.waktu_event.isoformat(),
        "status": new_event.status
    })

    return new_event
# ========================================================
# GET ALL EVENTS
# ========================================================
def get_events_controller(db: Session):
    return db.query(Event).order_by(Event.waktu_event.desc()).all()


# ========================================================
# GET EVENT BY ID
# ========================================================
def get_event_controller(db: Session, id_event: int):
    return db.query(Event).filter(Event.id_event == id_event).first()


# ========================================================
# UPDATE EVENT
# ========================================================
def update_event_controller(db: Session, id_event: int, status: str):
    event = db.query(Event).filter(Event.id_event == id_event).first()
    if event:
        event.status = status
        db.commit()
        return {"message": "Event updated"}
    return {"status": "error", "message": "Event not found"}


# ========================================================
# DELETE EVENT
# ========================================================
def delete_event_controller(db: Session, id_event: int):
    event = db.query(Event).filter(Event.id_event == id_event).first()
    if event:
        db.delete(event)
        db.commit()
        return {"message": "Event deleted"}
    return {"status": "error", "message": "Event not found"}