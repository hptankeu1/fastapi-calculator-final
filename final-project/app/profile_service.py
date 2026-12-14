"""Profile update and password change logic (kept separate from the routes so it can be unit-tested)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import PasswordChange, UserProfileUpdate
from app.security import hash_password, verify_password


class ProfileError(Exception):
    """A business-rule violation. `status_code` is the HTTP status the route should return."""

    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def apply_password_change(user: User, data: PasswordChange) -> str:
    """Verify the current password and return the bcrypt hash of the new one.

    Raises ProfileError(400) if the current password is wrong.
    """
    if not verify_password(data.current_password, user.password_hash):
        raise ProfileError("Current password is incorrect", 400)
    return hash_password(data.new_password)


def change_password(user: User, data: PasswordChange, db: Session) -> User:
    user.password_hash = apply_password_change(user, data)
    db.commit()
    db.refresh(user)
    return user


def update_profile(user: User, data: UserProfileUpdate, db: Session) -> User:
    """Update username/email after checking they are not taken by another user."""
    new_username = data.username
    new_email = data.email.lower() if data.email else None

    if new_username and new_username != user.username:
        taken = db.scalar(select(User).where(User.username == new_username, User.id != user.id))
        if taken:
            raise ProfileError("That username is already taken", 409)
        user.username = new_username

    if new_email and new_email != user.email:
        taken = db.scalar(select(User).where(User.email == new_email, User.id != user.id))
        if taken:
            raise ProfileError("That email is already registered", 409)
        user.email = new_email

    db.commit()
    db.refresh(user)
    return user
