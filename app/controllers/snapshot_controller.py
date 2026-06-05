from sqlalchemy.orm import Session
from app.models.snapshot import Snapshot


def create_snapshot_controller(
    db: Session,
    id_event: int,
    image_url: str
):
    new_snapshot = Snapshot(
        id_event=id_event,
        image_url=image_url
    )

    db.add(new_snapshot)
    db.commit()
    db.refresh(new_snapshot)

    return {
        "message": "Snapshot created",
        "data": new_snapshot
    }


def get_snapshots_controller(db: Session):
    return db.query(Snapshot).all()


def get_snapshot_controller(db: Session, id_snapshot: int):
    return db.query(Snapshot).filter(
        Snapshot.id_snapshot == id_snapshot
    ).first()


def delete_snapshot_controller(
    db: Session,
    id_snapshot: int
):
    snapshot = db.query(Snapshot).filter(
        Snapshot.id_snapshot == id_snapshot
    ).first()

    db.delete(snapshot)
    db.commit()

    return {
        "message": "Snapshot deleted"
    }