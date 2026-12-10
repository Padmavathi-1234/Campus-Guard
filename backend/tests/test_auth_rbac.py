from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from app.auth import (
    TOKEN_ALGORITHM,
    hash_password,
    issue_token,
    verify_password,
    verify_token,
)
from app.config import Settings
from app.models import User, UserRole
from fastapi import HTTPException


@pytest.fixture
def settings() -> Settings:
    return Settings(app_env="test", jwt_secret="test-secret", _env_file=None)


@pytest.fixture
def student() -> User:
    return User(
        id=12,
        name="Student One",
        email="student@example.test",
        role=UserRole.STUDENT,
        zone_id=3,
        password_hash="not-used-here",
    )


def test_hash_is_bcrypt_and_verifies() -> None:
    password_hash = hash_password("correct horse battery staple")

    assert password_hash.startswith("$2b$")
    assert password_hash != "correct horse battery staple"
    assert verify_password("correct horse battery staple", password_hash) is True


def test_wrong_password_does_not_verify() -> None:
    password_hash = hash_password("correct horse battery staple")

    assert verify_password("wrong password", password_hash) is False
    assert verify_password("correct horse battery staple", "not-a-hash") is False


def test_issued_token_carries_subject_role_zone_and_expiry(
    settings: Settings, student: User
) -> None:
    token = issue_token(student, settings=settings)
    claims = jwt.decode(token, settings.jwt_secret, algorithms=[TOKEN_ALGORITHM])

    assert claims["sub"] == "12"
    assert claims["role"] == "student"
    assert claims["zone_id"] == 3
    assert claims["exp"] > claims["iat"]


def test_verify_token_normalises_claims(settings: Settings, student: User) -> None:
    token = issue_token(student, settings=settings)

    claims = verify_token(token, settings=settings)

    assert claims["sub"] == 12
    assert claims["role"] is UserRole.STUDENT
    assert claims["zone_id"] == 3


def test_expired_token_is_rejected(settings: Settings, student: User) -> None:
    past = datetime.now(UTC) - timedelta(hours=2)
    token = issue_token(student, settings=settings, now=past)

    with pytest.raises(HTTPException) as excinfo:
        verify_token(token, settings=settings)

    assert excinfo.value.status_code == 401
    assert excinfo.value.detail == "Invalid or expired token."


def test_tampered_token_is_rejected(settings: Settings, student: User) -> None:
    token = issue_token(student, settings=settings)
    tampered = token[:-2] + ("aa" if token[-2:] != "aa" else "bb")

    with pytest.raises(HTTPException) as excinfo:
        verify_token(tampered, settings=settings)

    assert excinfo.value.status_code == 401


def test_token_signed_with_another_secret_is_rejected(
    settings: Settings, student: User
) -> None:
    other = Settings(app_env="test", jwt_secret="another-secret", _env_file=None)
    token = issue_token(student, settings=other)

    with pytest.raises(HTTPException):
        verify_token(token, settings=settings)


def test_missing_required_claim_is_rejected(settings: Settings) -> None:
    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        settings.jwt_secret,
        algorithm=TOKEN_ALGORITHM,
    )

    with pytest.raises(HTTPException) as excinfo:
        verify_token(token, settings=settings)

    assert excinfo.value.status_code == 401
