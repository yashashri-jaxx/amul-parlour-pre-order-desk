from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends

from conftest import auth

from app.config import JWT_SECRET
from app.database import SessionLocal
from app.deps import require_roles
from app.main import app
from app.models import User
from app.security import decode_access_token


# ==========================================
# TEMPORARY ADMIN-ONLY TEST ROUTE
# ==========================================

@app.get("/admin/ping")
def admin_ping(
    current_user: User = Depends(require_roles("admin"))
):
    return {"message": "Admin access successful"}


# ==========================================
# TEST 1: SUCCESSFUL REGISTRATION
# ==========================================

def test_register_success(client):

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Test Customer",
            "email": "newcustomer@mail.test",
            "password": "StrongPass123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["full_name"] == "Test Customer"
    assert data["email"] == "newcustomer@mail.test"
    assert data["role"] == "customer"
    assert data["parlour_id"] is None

    assert "password" not in data
    assert "hashed_password" not in data


# ==========================================
# TEST 2: DUPLICATE EMAIL
# ==========================================

def test_duplicate_email(client):

    first = client.post(
        "/auth/register",
        json={
            "full_name": "Duplicate User",
            "email": "duplicate@mail.test",
            "password": "StrongPass123"
        }
    )

    second = client.post(
        "/auth/register",
        json={
            "full_name": "Duplicate User",
            "email": "DUPLICATE@mail.test",
            "password": "StrongPass123"
        }
    )

    assert first.status_code == 201
    assert second.status_code == 409


# ==========================================
# TEST 3: PASSWORD EXCEEDING 72 BYTES
# ==========================================

def test_register_long_password(client):

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Long Password",
            "email": "longpassword@mail.test",
            "password": "é" * 40
        }
    )

    assert response.status_code == 422


# ==========================================
# TEST 4: SUCCESSFUL LOGIN
# ==========================================

def test_login_success(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "customer1@mail.test",
            "password": "Amul@2606"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 1800

    claims = decode_access_token(data["access_token"])

    assert claims["sub"] == "8"
    assert claims["role"] == "customer"


# ==========================================
# TEST 5: WRONG PASSWORD
# ==========================================

def test_wrong_password(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "customer1@mail.test",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401

    assert response.json()["detail"] == "Invalid email or password"


# ==========================================
# TEST 6: LOGIN WITH 80-BYTE PASSWORD
# ==========================================

def test_login_long_password(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "customer1@mail.test",
            "password": "é" * 40
        }
    )

    assert response.status_code == 401

    assert response.json()["detail"] == "Invalid email or password"


# ==========================================
# TEST 7: ACCESS WITHOUT TOKEN
# ==========================================

def test_user_without_token(client):

    response = client.get("/users/me")

    assert response.status_code == 401


# ==========================================
# TEST 8: FORGED TOKEN
# ==========================================

def test_forged_token(client):

    token = jwt.encode(
        {
            "sub": "1",
            "role": "admin",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5)
        },
        "different-secret-which-is-not-the-real-key",
        algorithm="HS256"
    )

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


# ==========================================
# TEST 9: EXPIRED TOKEN
# ==========================================

def test_expired_token(client):

    token = jwt.encode(
        {
            "sub": "8",
            "role": "customer",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=5)
        },
        JWT_SECRET,
        algorithm="HS256"
    )

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401

    assert "x-process-time" in response.headers


# ==========================================
# TEST 10: PASSWORD HASH STORAGE
# ==========================================

def test_password_hash(client):

    password = "StrongPass123"

    client.post(
        "/auth/register",
        json={
            "full_name": "Hash Test User",
            "email": "hashcheck@mail.test",
            "password": password
        }
    )

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.email == "hashcheck@mail.test"
        ).first()

        assert user is not None
        assert user.hashed_password != password
        assert user.hashed_password.startswith(
            ("$2a$", "$2b$", "$2y$")
        )

    finally:
        db.close()


# ==========================================
# TEST 11: ROLE PERMISSION
# ==========================================

def test_role_permission(client):

    # Customer must not access admin endpoint
    customer_headers = auth(
        client,
        "customer1@mail.test"
    )

    response = client.get(
        "/admin/ping",
        headers=customer_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Access Denied"

    # Manager must not access admin endpoint
    manager_headers = auth(
        client,
        "manager1@desk.test"
    )

    response = client.get(
        "/admin/ping",
        headers=manager_headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Access Denied"


    # Admin should have access
    admin_headers = auth(
        client,
        "admin@desk.test"
    )

    response = client.get(
        "/admin/ping",
        headers=admin_headers
    )

    assert response.status_code == 200


# ==========================================
# TEST 12: DOCS PROCESS TIME HEADER
# ==========================================

def test_docs_process_time(client):

    response = client.get("/docs")

    assert response.status_code == 200
    assert "x-process-time" in response.headers

    process_time = response.headers["x-process-time"]

    assert len(process_time.split(".")[1]) == 6