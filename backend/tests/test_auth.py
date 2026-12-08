from datetime import timedelta

import jwt
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


def test_register_success_hides_password_and_normalizes_email(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "Researcher@Example.com", "password": "StrongPassword123!"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "researcher@example.com"
    assert "id" in body
    assert "created_at" in body
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    payload = {"email": "dup@example.com", "password": "StrongPassword123!"}
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post(
        "/api/auth/register",
        json={"email": "DUP@EXAMPLE.COM", "password": "AnotherPassword123!"},
    )
    assert second.status_code == 409


def test_register_rejects_short_password_and_invalid_email(client: TestClient) -> None:
    bad_email = client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "StrongPassword123!"},
    )
    assert bad_email.status_code == 422

    short_pw = client.post(
        "/api/auth/register",
        json={"email": "valid@example.com", "password": "short"},
    )
    assert short_pw.status_code == 422


def test_login_success_and_me_endpoint(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": "StrongPassword123!"},
    )

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "ALICE@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "alice@example.com"
    token = body["access_token"]

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alice@example.com"


def test_login_wrong_password_or_unknown_user_returns_401(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "bob@example.com", "password": "CorrectPassword123!"},
    )

    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword123!"},
    )
    assert wrong_pw.status_code == 401

    unknown_user = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "CorrectPassword123!"},
    )
    assert unknown_user.status_code == 401


def test_protected_endpoint_rejects_missing_invalid_and_expired_jwt(
    client: TestClient,
    db_session: Session,
) -> None:
    # 1. Missing token
    missing = client.get("/api/auth/me")
    assert missing.status_code == 401

    # 2. Malformed token
    malformed = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.valid.jwt"})
    assert malformed.status_code == 401

    # 3. Valid structure signed with wrong secret
    wrong_secret_token = jwt.encode(
        {"sub": "00000000-0000-0000-0000-000000000000", "exp": 9999999999, "type": "access"},
        "wrong-secret-key",
        algorithm="HS256",
    )
    wrong_sig = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {wrong_secret_token}"},
    )
    assert wrong_sig.status_code == 401

    # 4. Expired token for a real user
    settings = get_settings()
    auth_service = AuthService(UserRepository(db_session), settings)
    user = auth_service.register_user("expired@example.com", "StrongPassword123!")
    expired_token = auth_service.create_access_token(
        user.id,
        expires_delta=timedelta(seconds=-5),
    )
    expired = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired.status_code == 401