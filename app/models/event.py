from sqlalchemy import Column, BigInteger, String, Text, ForeignKey, Float, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base

class Event(Base):
    __tablename__ = "events"

    id_event = Column(
        BigInteger,
        primary_key=True,
        index=True
    )

    id_camera = Column(
        BigInteger,
        ForeignKey("camera.id_camera")
    )

    jenis_event = Column(String(50))
    deskripsi = Column(Text)

    waktu_event = Column(
        TIMESTAMP,
        server_default=func.now()
    )

    status = Column(
        String(20),
        default="baru"
    )

    confidence = Column(Float)

    camera = relationship(
        "Camera",
        back_populates="events"
    )

    snapshots = relationship(
        "Snapshot",
        back_populates="event"
    )