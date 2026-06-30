from fastapi import status
from fastapi.testclient import TestClient


def test_user_registration_and_roles(client: TestClient) -> None:
    # 1. Register first user (should automatically become ADMIN)
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@example.com",
            "username": "adminuser",
            "password": "supersecurepassword123",
        },
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "admin@example.com"
    assert data["username"] == "adminuser"
    assert data["role"] == "ADMIN"
    assert data["is_active"] is True
    assert "id" in data

    # 2. Register second user (should become default VIEWER)
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "viewer@example.com",
            "username": "vieweruser",
            "password": "anotherpassword789",
        },
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "viewer@example.com"
    assert data["username"] == "vieweruser"
    assert data["role"] == "VIEWER"


def test_duplicate_user_registration_prevention(client: TestClient) -> None:
    # Register first user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "username": "testuser",
            "password": "password12345",
        },
    )

    # Register again with duplicate email
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "username": "differentusername",
            "password": "password12345",
        },
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "email" in response.json()["detail"].lower()

    # Register again with duplicate username
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "different@example.com",
            "username": "testuser",
            "password": "password12345",
        },
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "username" in response.json()["detail"].lower()


def test_user_login_flows(client: TestClient) -> None:
    # Register a user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "auth@example.com",
            "username": "authuser",
            "password": "secretpassword123",
        },
    )

    # Test login via standard OAuth2 request form (Form Data)
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "authuser", "password": "secretpassword123"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"

    # Test login via JSON payload
    response = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "auth@example.com", "password": "secretpassword123"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert "access_token" in response.json()

    # Test invalid password
    response = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "authuser", "password": "wrongpassword"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_read_current_user_profile(client: TestClient) -> None:
    # Register user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "username": "profileuser",
            "password": "password999",
        },
    )

    # Login to get token
    login_resp = client.post(
        "/api/v1/auth/login/json",
        json={"username_or_email": "profileuser", "password": "password999"},
    )
    token = login_resp.json()["access_token"]

    # Try fetching profile without token
    unauthorized_resp = client.get("/api/v1/auth/me")
    assert unauthorized_resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Fetch profile with valid bearer token
    profile_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile_resp.status_code == status.HTTP_200_OK
    data = profile_resp.json()
    assert data["username"] == "profileuser"
    assert data["email"] == "profile@example.com"
