# test_db.py

from app.database import engine

connection = engine.connect()

print("Database connected!")