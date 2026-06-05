from sqlalchemy import Column, BigInteger, Text, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base

class Snapshot(Base):
    __tablename__ = "snapshots"

    id_snapshot = Column(
        BigInteger,
        primary_key=True,
        index=True
    )

    id_event = Column(
        BigInteger,
        ForeignKey("events.id_event")
    )

    image_url = Column(Text)

    created_at = Column(
        TIMESTAMP,
        server_default=func.now()
    )

    event = relationship(
        "Event",
        back_populates="snapshots"
    )