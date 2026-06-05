from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# --- TAMBAHKAN PARAMETER INI ---
# Ini yang bikin Supabase nggak gampang mutus koneksi secara sepihak
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,     # Cek koneksi sebelum dipakai (mencegah crash)
    pool_recycle=3600,      # Refresh koneksi setiap 1 jam
    connect_args={"connect_timeout": 10} # Kasih batas waktu agar tidak nge-hang
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()