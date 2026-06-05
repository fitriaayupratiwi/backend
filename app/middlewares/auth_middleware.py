from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from jose import jwt, JWTError

SECRET_KEY = "safewatch-secret-key"
ALGORITHM = "HS256"

security = HTTPBearer()


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    try:

        token = credentials.credentials

        print("TOKEN:")
        print(token)

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        print("PAYLOAD:")
        print(payload)

        return payload

    except JWTError as e:

        print("JWT ERROR:")
        print(e)

        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )