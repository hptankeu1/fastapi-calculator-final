from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserCreate(BaseModel):
    """Registration data. If username is omitted it is derived from the email."""
    email: EmailStr = Field(examples=["alice@example.com"])
    password: str = Field(min_length=8, max_length=128, examples=["Secret123"])
    username: str | None = Field(default=None, min_length=3, max_length=50,
                                 pattern=r"^[A-Za-z0-9_]+$", examples=["alice"])

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
            raise ValueError("Password must contain at least one letter and one digit")
        return v


class UserLogin(BaseModel):
    """Log in with the email or the username.

    Accepts either {"email": ..., "password": ...} or
    {"username_or_email": ..., "password": ...}.
    """
    username_or_email: str = Field(min_length=3, examples=["alice@example.com"])
    password: str = Field(min_length=1, examples=["Secret123"])

    @model_validator(mode="before")
    @classmethod
    def accept_email_or_username_key(cls, data):
        if isinstance(data, dict) and "username_or_email" not in data:
            ident = data.get("email") or data.get("username")
            if ident is not None:
                data = {**data, "username_or_email": ident}
        return data


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


def _check_strength(v: str) -> str:
    if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
        raise ValueError("Password must contain at least one letter and one digit")
    return v


class UserProfileUpdate(BaseModel):
    """Update username and/or email. At least one field is required."""
    username: str | None = Field(default=None, min_length=3, max_length=50,
                                 pattern=r"^[A-Za-z0-9_]+$", examples=["alice_new"])
    email: EmailStr | None = Field(default=None, examples=["alice.new@example.com"])

    @model_validator(mode="after")
    def at_least_one_field(self):
        if self.username is None and self.email is None:
            raise ValueError("Provide a username or an email to update")
        return self


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, examples=["Secret123"])
    new_password: str = Field(min_length=8, max_length=128, examples=["NewSecret456"])
    confirm_new_password: str = Field(examples=["NewSecret456"])

    @field_validator("new_password")
    @classmethod
    def new_password_strength(cls, v: str) -> str:
        return _check_strength(v)

    @model_validator(mode="after")
    def passwords_consistent(self):
        if self.new_password != self.confirm_new_password:
            raise ValueError("New passwords do not match")
        if self.new_password == self.current_password:
            raise ValueError("New password must be different from the current password")
        return self


class MessageResponse(BaseModel):
    message: str
