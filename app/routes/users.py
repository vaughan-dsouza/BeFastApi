from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlmodel import Session, select, SQLModel
from typing import List
from datetime import timedelta, datetime

from app.database import get_session
from app.models.models import User
from app.models.tokens import PasswordReset, RefreshToken

from app.auth import (
    create_access_token,
    authenticate_user,
    rotate_refresh_token,
    get_password_hash,
    create_rotating_refresh_token
)

from app.utils.tokens import new_token_urlsafe, hash_token

class UserCreate(SQLModel):
    name: str
    password: str
    role: str   # You will remove this later for registration

class UserLogin(SQLModel):
    name: str
    password: str

router = APIRouter(prefix="/users", tags=["users"])

@router.get("", response_model=List[User])
def get_users(session: Session = Depends(get_session)):
    return session.exec(select(User)).all()

@router.post("")
def create_user(payload: UserCreate, session: Session = Depends(get_session)):
    if session.exec(select(User).where(User.name == payload.name)).first():
        raise HTTPException(status_code=409, detail="User already exists")

    hashed_pw = get_password_hash(payload.password)
    user = User(
        name=payload.name,
        password=hashed_pw,
        role=payload.role
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return {"message": "User created"}

@router.post("/login")
def login_user(payload: UserLogin, response: Response, session: Session = Depends(get_session)):
    db_user = authenticate_user(session, payload.name, payload.password)
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Create access token
    payload_data = {"id": db_user.id, "name": db_user.name, "role": db_user.role}
    access_token = create_access_token(payload_data)

    # Create rotating refresh token (DB stored)
    refresh_token_raw = create_rotating_refresh_token(session, db_user.id)

    # Set cookies
    response.set_cookie("accessToken", access_token, httponly=True, samesite="strict", max_age=3600)
    response.set_cookie("refreshToken", refresh_token_raw, httponly=True, samesite="lax", max_age=7 * 24 * 3600)

    return {"message": "Logged in"}

@router.post("/logout")
def logout_user(response: Response):
    response.delete_cookie("accessToken")
    response.delete_cookie("refreshToken")
    return {"message": "Logged out"}

@router.post("/refresh")
def refresh(request: Request, response: Response, session: Session = Depends(get_session)):
    raw_refresh = request.cookies.get("refreshToken")
    if not raw_refresh:
        raise HTTPException(status_code=401, detail="No refresh token provided")

    # Rotate: revoke old + return new raw token
    user, new_refresh_raw = rotate_refresh_token(session, raw_refresh)

    # New access token
    payload = {"id": user.id, "name": user.name, "role": user.role}
    new_access = create_access_token(payload)

    # Set cookies again
    response.set_cookie("accessToken", new_access, httponly=True, samesite="strict", max_age=3600)
    response.set_cookie("refreshToken", new_refresh_raw, httponly=True, samesite="lax", max_age=7 * 24 * 3600)

    return {"message": "Token rotated"}

@router.post("/password-reset-request")
def password_reset_request(payload: dict, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.name == payload.get("name"))).first()

    # Security: Always return success even if not found
    if not user:
        return {"message": "If that user exists, a reset link has been sent"}

    raw = new_token_urlsafe(32)
    h = hash_token(raw)
    expires = datetime.utcnow() + timedelta(hours=1)

    pr = PasswordReset(
        user_id=user.id,
        token_hash=h,
        expires_at=expires
    )

    session.add(pr)
    session.commit()

    # TODO: send email
    return {"message": "Password reset created", "reset_token": raw}

@router.post("/password-reset")
def password_reset(payload: dict, session: Session = Depends(get_session)):
    token = payload.get("token")
    new_password = payload.get("new_password")

    if not token or not new_password:
        raise HTTPException(400, "Missing token or password")

    h = hash_token(token)

    rec = session.exec(
        select(PasswordReset).where(PasswordReset.token_hash == h)
    ).first()

    if not rec or rec.used or rec.expires_at < datetime.utcnow():
        raise HTTPException(400, "Invalid or expired token")

    # Update password
    user = session.get(User, rec.user_id)
    user.password = get_password_hash(new_password)
    session.add(user)

    # Mark reset token used
    rec.used = True
    session.add(rec)

    # Revoke all refresh tokens for the user (logout from all devices)
    session.exec(
        RefreshToken.__table__.update()
        .where(RefreshToken.user_id == user.id)
        .values(revoked=True)
    )

    session.commit()

    return {"message": "Password reset successful"}
