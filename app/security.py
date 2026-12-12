from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
import jwt

from app.config import JWT_SECRET, TOKEN_MINUTES


# Configure password hashing with bcrypt
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


# Hash a password
def hash_password(password: str) -> str:

    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password cannot exceed 72 bytes")

    return pwd_context.hash(password)


# Verify a password
def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    if len(plain_password.encode("utf-8")) > 72:
        return False

    try:
        return pwd_context.verify(
            plain_password,
            hashed_password
        )
    except ValueError:
        return False

   # ==========================================
# JWT TOKEN CREATION
# ==========================================

def create_access_token(user_id: int, role: str) -> str:

    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expiration
    }

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm="HS256"
    )

    return token


# ==========================================
# JWT TOKEN VERIFICATION
# ==========================================

def decode_access_token(token: str) -> dict:

    payload = jwt.decode(
        token,
        JWT_SECRET,
        algorithms=["HS256"]
    )

    return payload 


