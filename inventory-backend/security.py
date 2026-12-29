import os
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"

security = HTTPBearer(auto_error=False)


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Token required"
        )

    if not SECRET_KEY:
        raise HTTPException(
            status_code=503,
            detail="JWT configuration missing"
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            audience="inventory-service",
            issuer="msoa-auth",
            options={"require": ["exp", "sub", "iss", "aud"]}
        )

        return payload

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )


def require_write(payload=Depends(verify_token)):
    if "inventory:write" not in payload.get("scope", "").split():
        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )

    return payload

def require_read(payload=Depends(verify_token)):
    if "inventory:read" not in payload.get("scope", "").split():
        raise HTTPException(
            status_code=403,
            detail="Permission denied"
        )
    return payload
