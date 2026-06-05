from jose import jwt, JWTError # Tambahkan JWTError di sini
from datetime import datetime, timedelta

SECRET_KEY = "safewatch-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({
        "exp": expire
    })

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt

# ====================================
# TAMBAHKAN FUNGSI INI DI PALING BAWAH
# ====================================
def verify_token(token: str):
    try:
        # Decode token menggunakan SECRET_KEY dan ALGORITHM yang sama
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload  # Mengembalikan data dict seperti {"user_id": 1, "exp": ...}
    except JWTError:
        raise Exception("Token tidak valid atau sudah kedaluwarsa")