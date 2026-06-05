from sqlalchemy import Column, BigInteger, String, Text, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base

class Camera(Base):
    __tablename__ = "camera"

    id_camera = Column(
        BigInteger,
        primary_key=True,
        index=True
    )

    id_user = Column(
        BigInteger,
        ForeignKey("users.id_user")
    )

    nama_camera = Column(String(50))
    lokasi = Column(String(100))
    rtp_url = Column(Text)

    status = Column(
        String(20),
        default="active"
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.now()
    )

    user = relationship(
        "User",
        back_populates="cameras"
    )

    events = relationship(
        "Event",
        back_populates="camera"
    )