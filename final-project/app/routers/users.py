"""User registration and login.

Two sets of routes share the same logic:
  * /register and /login        -> JWT auth routes used by the front-end (return a token)
  * /users/register, /users/login -> API routes from Module 12 (kept for compatibility)
"""
import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.profile_service import ProfileError, change_password, update_profile
from app.schemas import (
    MessageResponse, PasswordChange, Token, UserCreate, UserLogin, UserProfileUpdate, UserRead,
)
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/users", tags=["users"])
auth_router = APIRouter(tags=["auth"])


# ---------- shared logic ----------

def _username_from_email(email: str, db: Session) -> str:
    base = re.sub(r"[^A-Za-z0-9_]", "_", email.split("@")[0])[:40] or "user"
    if len(base) < 3:
        base = f"{base}_user"
    candidate, n = base, 1
    while db.scalar(select(User).where(User.username == candidate)):
        n += 1
        candidate = f"{base}{n}"
    return candidate


def create_user(payload: UserCreate, db: Session) -> User:
    email = payload.email.lower()
    conditions = [User.email == email]
    if payload.username:
        conditions.append(User.username == payload.username)
    if db.scalar(select(User).where(or_(*conditions))):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Username or email already registered")
    user = User(
        username=payload.username or _username_from_email(email, db),
        email=email,
        password_hash=hash_password(payload.password),   # never store plain text
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(payload: UserLogin, db: Session) -> User:
    ident = payload.username_or_email.strip()
    user = db.scalar(
        select(User).where(or_(User.username == ident, User.email == ident.lower()))
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Invalid email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return user


def token_for(user: User) -> Token:
    return Token(access_token=create_access_token(user.id), user=UserRead.model_validate(user))


# ---------- JWT auth routes (front-end) ----------

@auth_router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register_jwt(payload: UserCreate, db: Session = Depends(get_db)):
    """Register a new user and return a JWT right away."""
    return token_for(create_user(payload, db))


@auth_router.post("/login", response_model=Token)
def login_jwt(payload: UserLogin, db: Session = Depends(get_db)):
    """Valid credentials -> JWT. Invalid -> 401."""
    return token_for(authenticate(payload, db))


# ---------- /users API routes (Module 12) ----------

@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    return create_user(payload, db)


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    return token_for(authenticate(payload, db))


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)):
    return current_user


# ---------- Profile & password (final project feature) ----------

@router.put("/me", response_model=UserRead)
@router.patch("/me", response_model=UserRead)
def update_me(payload: UserProfileUpdate, db: Session = Depends(get_db),
              current_user: User = Depends(get_current_user)):
    """Update the logged-in user's username and/or email."""
    try:
        return update_profile(current_user, payload, db)
    except ProfileError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)


@router.post("/me/change-password", response_model=MessageResponse)
def change_my_password(payload: PasswordChange, db: Session = Depends(get_db),
                       current_user: User = Depends(get_current_user)):
    """Verify the current password, then store a bcrypt hash of the new one."""
    try:
        change_password(current_user, payload, db)
    except ProfileError as err:
        raise HTTPException(status_code=err.status_code, detail=err.message)
    return MessageResponse(message="Password changed successfully. Please log in again.")
