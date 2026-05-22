from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import UserRole
from app.models.user import User
from tests.conftest import register_and_login


def test_submit_job_requires_authentication(client: TestClient):
    response = client.post(
        "/api/v1/jobs",
        json={"workflow_name": "summarize_document", "input_payload": {"text": "hello"}},
    )

    assert response.status_code == 401


def test_submit_job_creates_pending_job(client: TestClient):
    token = register_and_login(client)

    response = client.post(
        "/api/v1/jobs",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "workflow_name": "summarize_document",
            "input_payload": {"text": "Queue this work for background processing."},
        },
    )

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "pending"
    assert body["workflow_name"] == "summarize_document"


def test_user_cannot_access_another_users_job(client: TestClient):
    owner_token = register_and_login(client, "owner@example.com")
    other_token = register_and_login(client, "other@example.com")

    created = client.post(
        "/api/v1/jobs",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"workflow_name": "summarize_document", "input_payload": {"text": "private"}},
    )
    job_id = created.json()["id"]

    response = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 403


def test_admin_can_access_user_job(client: TestClient, db_session: Session):
    owner_token = register_and_login(client, "owner@example.com")
    register_and_login(client, "admin@example.com")

    admin = db_session.scalar(select(User).where(User.email == "admin@example.com"))
    assert admin is not None
    admin.role = UserRole.ADMIN
    db_session.commit()

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "super-secure-password"},
    )
    admin_token = admin_login.json()["access_token"]

    created = client.post(
        "/api/v1/jobs",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"workflow_name": "summarize_document", "input_payload": {"text": "visible"}},
    )
    job_id = created.json()["id"]

    response = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == job_id


def test_cancel_pending_job(client: TestClient):
    token = register_and_login(client)

    created = client.post(
        "/api/v1/jobs",
        headers={"Authorization": f"Bearer {token}"},
        json={"workflow_name": "summarize_document", "input_payload": {"text": "cancel me"}},
    )

    response = client.post(
        f"/api/v1/jobs/{created.json()['id']}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"

