from sqlalchemy import Column, BigInteger, String, TIMESTAMP
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base

class User(Base):
    __tablename__ = "users"

    id_user = Column(BigInteger, primary_key=True, index=True)

    nama = Column(String(50))
    email = Column(String(50), unique=True)
    password = Column(String(255))

    created_at = Column(
        TIMESTAMP,
        server_default=func.now()
    )

    cameras = relationship(
        "Camera",
        back_populates="user"
    )