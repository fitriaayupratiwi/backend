from sqlalchemy import Column, BigInteger, Float, Integer

from app.database import Base

class Setting(Base):
    __tablename__ = "settings"

    id_setting = Column(BigInteger, primary_key=True, index=True)

    confidence_threshold = Column(Float, default=0.7)

    cooldown_seconds = Column(Integer, default=30)