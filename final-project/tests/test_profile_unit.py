"""Unit tests for the profile / password-change logic (no database)."""
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.profile_service import ProfileError, apply_password_change
from app.schemas import PasswordChange, UserProfileUpdate
from app.security import hash_password, verify_password


def make_user(password="Secret123"):
    return SimpleNamespace(username="alice", email="alice@example.com",
                           password_hash=hash_password(password))


def test_apply_password_change_returns_new_bcrypt_hash():
    user = make_user()
    data = PasswordChange(current_password="Secret123", new_password="NewPass456",
                          confirm_new_password="NewPass456")
    new_hash = apply_password_change(user, data)
    assert new_hash.startswith("$2")
    assert new_hash != user.password_hash
    assert verify_password("NewPass456", new_hash)
    assert not verify_password("Secret123", new_hash)


def test_apply_password_change_rejects_wrong_current_password():
    data = PasswordChange(current_password="WrongPass1", new_password="NewPass456",
                          confirm_new_password="NewPass456")
    with pytest.raises(ProfileError) as exc:
        apply_password_change(make_user(), data)
    assert exc.value.status_code == 400


@pytest.mark.parametrize(
    "current,new,confirm",
    [
        ("Secret123", "short1", "short1"),            # too short
        ("Secret123", "nodigitshere", "nodigitshere"),  # no digit
        ("Secret123", "NewPass456", "NewPass789"),    # mismatch
        ("Secret123", "Secret123", "Secret123"),      # same as current
        ("", "NewPass456", "NewPass456"),             # current missing
    ],
)
def test_password_change_schema_rejects_invalid(current, new, confirm):
    with pytest.raises(ValidationError):
        PasswordChange(current_password=current, new_password=new, confirm_new_password=confirm)


def test_profile_update_schema():
    assert UserProfileUpdate(username="bob_1").username == "bob_1"
    assert UserProfileUpdate(email="b@example.com").email == "b@example.com"
    with pytest.raises(ValidationError):
        UserProfileUpdate()                       # nothing to update
    with pytest.raises(ValidationError):
        UserProfileUpdate(username="x")           # too short
    with pytest.raises(ValidationError):
        UserProfileUpdate(username="bad name!")   # invalid characters
    with pytest.raises(ValidationError):
        UserProfileUpdate(email="not-an-email")
