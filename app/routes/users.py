from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import Session, select, SQLModel
from app.models.models import User
from app.database import get_session
from app.auth import create_access_token, create_refresh_token, get_password_hash, authenticate_user
from typing import List
from app.helper import dd

class UserCreate(SQLModel):
    name: str
    password: str
    role: str   #technically should not be sent at time of register.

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
    # dd(user.password)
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
    data = {"id": db_user.id, "name": db_user.name, "role": db_user.role}
    access_token = create_access_token(data)
    refresh_token = create_refresh_token(data)
    response.set_cookie("accessToken", access_token, httponly=True, samesite="strict", max_age=3600)
    response.set_cookie("refreshToken", refresh_token, httponly=True, samesite="lax", max_age=7*24*3600)
    return {"message": "Logged in"}

"""samesite="strict" for access token (best for auth)
refresh token uses lax so it can be sent on simple requests"""

@router.post("/logout")
def logout_user(response: Response):
    response.delete_cookie("accessToken")
    response.delete_cookie("refreshToken")
    return {"message": "Logged out"}
