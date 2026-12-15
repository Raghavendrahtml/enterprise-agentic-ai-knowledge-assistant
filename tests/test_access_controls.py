from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import APIUser, Settings
from app.main import app
from app.schemas import UserRole


def headers(user: str) -> dict[str, str]:
    return {"X-API-Key": f"test-{user}"}


def test_missing_wrong_key_and_role_spoof() -> None:
    with TestClient(app) as client:
        assert client.get("/v1/me").status_code == 401
        assert client.get("/v1/me", headers={"X-API-Key": "wrong"}).status_code == 401
        me = client.get("/v1/me", headers=headers("viewer"))
        assert me.json() == {"subject": "viewer", "role": "viewer"}
        response = client.get("/v1/me", headers={**headers("viewer"), "X-Role": "admin"})
        assert response.status_code == 403
        assert client.get("/v1/audit", headers=headers("viewer")).status_code == 403


def test_document_permissions_duplicate_and_catalog() -> None:
    unique = uuid4().hex
    with TestClient(app) as client:
        payload = {
            "title": f"Restricted policy {unique}",
            "content": f"Confidential demonstration policy {unique}: revenue table sample.",
            "access_level": "restricted",
        }
        assert (
            client.post("/v1/documents", headers=headers("viewer"), json=payload).status_code == 403
        )
        assert (
            client.post("/v1/documents", headers=headers("admin"), json=payload).status_code == 201
        )
        assert (
            client.post("/v1/documents", headers=headers("admin"), json=payload).status_code == 409
        )

        for user in ("viewer", "analyst"):
            docs = client.get("/v1/documents", headers=headers(user)).json()
            assert not any(unique in d["title"] for d in docs)
            response = client.post(
                "/v1/query",
                headers=headers(user),
                json={"question": "What documents are available?"},
            )
            assert unique not in response.json()["answer"]

        docs = client.get("/v1/documents", headers=headers("admin")).json()
        assert any(unique in d["title"] for d in docs)


def test_history_is_identity_scoped() -> None:
    unique = uuid4().hex
    conversation_id = uuid4().hex
    with TestClient(app) as client:
        payload = {
            "title": f"Internal procedure {unique}",
            "content": f"Procedure {unique} records the escalation owner and update cadence.",
            "access_level": "internal",
        }
        assert (
            client.post("/v1/documents", headers=headers("admin"), json=payload).status_code == 201
        )
        question = {"question": f"Describe procedure {unique}", "conversation_id": conversation_id}
        first = client.post("/v1/query", headers=headers("analyst"), json=question)
        assert first.status_code == 200 and first.json()["citations"]
        same = client.post("/v1/query", headers=headers("analyst"), json=question)
        assert "1 earlier turn" in same.json()["answer"]
        other = client.post("/v1/query", headers=headers("analyst-other"), json=question)
        assert other.status_code == 200
        assert "earlier turn" not in other.json()["answer"]
        audit = client.get("/v1/audit", headers=headers("admin")).json()
        events = [event for event in audit if event["request_id"] == other.json()["request_id"]]
        assert events[0]["details"]["history_turns"] == 0


def test_production_rejects_demo_and_duplicate_keys() -> None:
    with pytest.raises(ValidationError, match="Production requires"):
        Settings(
            app_env="production",
            app_users={"viewer": APIUser(key="demo-viewer-key", role=UserRole.VIEWER)},
        )
    with pytest.raises(ValidationError, match="unique"):
        Settings(
            app_users={
                "one": APIUser(key="same-key", role=UserRole.VIEWER),
                "two": APIUser(key="same-key", role=UserRole.ADMIN),
            }
        )


def test_dashboard_and_static_assets_are_served() -> None:
    with TestClient(app) as client:
        assert "Enterprise Knowledge" in client.get("/").text
        assert client.get("/static/style.css").status_code == 200
        assert client.get("/static/app.js").status_code == 200
        assert len(client.get("/static/samples.json").json()) == 8
