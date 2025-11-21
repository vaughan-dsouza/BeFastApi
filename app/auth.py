from datetime import datetime, timedelta
from jose import jwt, JWTError
from fastapi import HTTPException, Depends, status, Request
from sqlmodel import Session, select
from passlib.hash import bcrypt
import os

from app.database import get_session
from app.models.models import User
from app.models.tokens import RefreshToken, PasswordReset
from app.utils.tokens import new_token_urlsafe, hash_token, token_expiry

from app.helper import dump

ACCESS_TOKEN_SECRET = os.getenv("ACCESS_TOKEN_SECRET")
REFRESH_TOKEN_SECRET = os.getenv("REFRESH_TOKEN_SECRET")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
REFRESH_TOKEN_EXPIRE_WEEKS = 1

def create_access_token(data: dict, expires_delta: int = ACCESS_TOKEN_EXPIRE_MINUTES):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_delta)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, ACCESS_TOKEN_SECRET, algorithm=ALGORITHM)

# def create_refresh_token(data: dict):
#     expire = datetime.utcnow() + timedelta(weeks=REFRESH_TOKEN_EXPIRE_WEEKS)
#     to_encode = {**data, "exp": expire}
#     return jwt.encode(to_encode, REFRESH_TOKEN_SECRET, algorithm=ALGORITHM)
def create_rotating_refresh_token(session: Session, user_id: int):
    raw_token = new_token_urlsafe()
    hashed = hash_token(raw_token)
    token_entry = RefreshToken(
        user_id=user_id,
        token_hash=hashed,
        expires_at=token_expiry(weeks=REFRESH_TOKEN_EXPIRE_WEEKS),
        revoked=False
    )
    session.add(token_entry)
    session.commit()
    return raw_token

def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.verify(plain, hashed)

def get_password_hash(password: str) -> str:
    #dump(password)
    return bcrypt.hash(password)

def authenticate_user(session: Session, name: str, password: str):
    user = session.exec(select(User).where(User.name == name)).first()
    if not user or not verify_password(password, user.password):
        return None
    return user

def get_current_user(request: Request):
    token = request.cookies.get("accessToken")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    try:
        payload = jwt.decode(token, ACCESS_TOKEN_SECRET, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")

def require_roles(*roles):
    def wrapper(user=Depends(get_current_user)):
        if user.get("role") not in roles:
            raise HTTPException(status_code=403, detail="Not authorized")
        return user
    return wrapper

def rotate_refresh_token(session: Session, raw_token: str):
    hashed = hash_token(raw_token)
    db_token = session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == hashed)
    ).first()
    if not db_token or db_token.revoked:
        raise HTTPException(status_code=403, detail="Refresh token invalid")
    if db_token.expires_at < datetime.utcnow():
        raise HTTPException(status_code=403, detail="Refresh token expired")
    # Revoke old
    db_token.revoked = True
    session.add(db_token)
    # Issue new
    user = session.get(User, db_token.user_id)
    new_raw = create_rotating_refresh_token(session, user.id)
    return user, new_raw
