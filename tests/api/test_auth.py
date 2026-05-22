from fastapi.testclient import TestClient


def test_register_and_login(client: TestClient):
    register_response = client.post(
        "/api/v1/auth/register",
        json={"email": "engineer@example.com", "password": "super-secure-password"},
    )

    assert register_response.status_code == 201
    assert register_response.json()["email"] == "engineer@example.com"
    assert "hashed_password" not in register_response.json()

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "engineer@example.com", "password": "super-secure-password"},
    )

    assert login_response.status_code == 200
    assert login_response.json()["token_type"] == "bearer"
    assert login_response.json()["access_token"]


def test_duplicate_registration_is_rejected(client: TestClient):
    payload = {"email": "duplicate@example.com", "password": "super-secure-password"}

    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 409

