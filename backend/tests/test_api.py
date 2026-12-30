"""Backend tests: auth, ticket creation, role permissions, dashboard.

Run from the backend folder:  python -m pytest tests -v
Uses a throwaway SQLite database so local data is never touched.
"""

import os

os.environ["DATABASE_URL"] = "sqlite:///./test_resolvehub.db"
os.environ["SECRET_KEY"] = "test-secret"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Role, User
from app.security import hash_password


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    # Seed one admin and one agent directly (public registration is employee-only).
    db = SessionLocal()
    db.add_all([
        User(name="Admin", email="admin@test.dev", role=Role.ADMIN.value,
             hashed_password=hash_password("adminpass1")),
        User(name="Agent", email="agent@test.dev", role=Role.AGENT.value,
             hashed_password=hash_password("agentpass1")),
    ])
    db.commit()
    db.close()
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register_employee(client, email="emp@test.dev"):
    response = client.post("/auth/register", json={
        "name": "Test Employee", "email": email, "password": "password123",
    })
    assert response.status_code == 201, response.text
    return response.json()


def login(client, email, password):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy"}


def test_register_login_and_me(client):
    data = register_employee(client)
    assert data["user"]["role"] == "employee"
    me = client.get("/auth/me", headers=auth_headers(data["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "emp@test.dev"

    logged_in = login(client, "emp@test.dev", "password123")
    assert logged_in["access_token"]

    wrong = client.post("/auth/login", json={
        "email": "emp@test.dev", "password": "wrong-password",
    })
    assert wrong.status_code == 401


def test_duplicate_email_rejected(client):
    response = client.post("/auth/register", json={
        "name": "Copy", "email": "emp@test.dev", "password": "password123",
    })
    assert response.status_code == 400


def test_unauthenticated_requests_rejected(client):
    assert client.get("/tickets").status_code == 401
    assert client.get("/dashboard/stats").status_code == 401


def test_employee_creates_ticket_and_sla_is_set(client):
    token = login(client, "emp@test.dev", "password123")["access_token"]
    response = client.post("/tickets", headers=auth_headers(token), json={
        "title": "Laptop screen flickering",
        "description": "The laptop screen flickers whenever I join a video call.",
        "category": "hardware",
        "priority": "high",
    })
    assert response.status_code == 201, response.text
    ticket = response.json()
    assert ticket["status"] == "open"
    assert ticket["due_date"] is not None  # SLA due date auto-assigned
    assert ticket["requester"]["email"] == "emp@test.dev"


def test_validation_rejects_short_title(client):
    token = login(client, "emp@test.dev", "password123")["access_token"]
    response = client.post("/tickets", headers=auth_headers(token), json={
        "title": "Hi", "description": "short",
    })
    assert response.status_code == 422


def test_employee_cannot_see_other_employees_tickets(client):
    other = register_employee(client, email="other@test.dev")
    created = client.post("/tickets", headers=auth_headers(other["access_token"]), json={
        "title": "Private ticket of another employee",
        "description": "This ticket belongs to a different employee account.",
        "category": "software", "priority": "low",
    })
    ticket_id = created.json()["id"]

    token = login(client, "emp@test.dev", "password123")["access_token"]
    assert client.get(f"/tickets/{ticket_id}", headers=auth_headers(token)).status_code == 403
    listing = client.get("/tickets", headers=auth_headers(token)).json()
    assert all(t["requester"]["email"] == "emp@test.dev" for t in listing["items"])


def test_employee_cannot_assign_or_list_users(client):
    token = login(client, "emp@test.dev", "password123")["access_token"]
    listing = client.get("/tickets", headers=auth_headers(token)).json()
    ticket_id = listing["items"][0]["id"]
    assign = client.post(
        f"/tickets/{ticket_id}/assign", headers=auth_headers(token),
        json={"assignee_id": 2},
    )
    assert assign.status_code == 403
    assert client.get("/users", headers=auth_headers(token)).status_code == 403


def test_admin_assigns_and_agent_resolves(client):
    admin_token = login(client, "admin@test.dev", "adminpass1")["access_token"]
    agent_token = login(client, "agent@test.dev", "agentpass1")["access_token"]

    agents = client.get("/users?role=agent", headers=auth_headers(admin_token))
    assert agents.status_code == 200
    agent_id = agents.json()[0]["id"]

    listing = client.get("/tickets?status=open", headers=auth_headers(admin_token)).json()
    assert listing["total"] >= 1
    ticket_id = listing["items"][0]["id"]

    assigned = client.post(
        f"/tickets/{ticket_id}/assign", headers=auth_headers(admin_token),
        json={"assignee_id": agent_id},
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["assignee"]["id"] == agent_id
    assert assigned.json()["status"] == "in_progress"

    comment = client.post(
        f"/tickets/{ticket_id}/comments", headers=auth_headers(agent_token),
        json={"body": "Investigating the issue now."},
    )
    assert comment.status_code == 201

    resolved = client.patch(
        f"/tickets/{ticket_id}/status", headers=auth_headers(agent_token),
        json={"status": "resolved"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["resolved_at"] is not None

    activity = client.get(
        f"/tickets/{ticket_id}/activity", headers=auth_headers(admin_token)
    ).json()
    assert len(activity) >= 3  # created, assigned, comment/status entries


def test_search_filter_and_pagination(client):
    admin_token = login(client, "admin@test.dev", "adminpass1")["access_token"]
    result = client.get(
        "/tickets?search=laptop&page=1&page_size=1", headers=auth_headers(admin_token)
    ).json()
    assert result["page"] == 1
    assert result["page_size"] == 1
    assert result["total"] >= 1
    assert "laptop" in result["items"][0]["title"].lower()


def test_dashboard_stats(client):
    admin_token = login(client, "admin@test.dev", "adminpass1")["access_token"]
    stats = client.get("/dashboard/stats", headers=auth_headers(admin_token))
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_tickets"] >= 2
    assert set(data["by_status"]) == {"open", "in_progress", "resolved", "closed"}
    assert data["agent_workload"]

    emp_token = login(client, "emp@test.dev", "password123")["access_token"]
    emp_stats = client.get("/dashboard/stats", headers=auth_headers(emp_token)).json()
    assert emp_stats["agent_workload"] == []  # employees don't see workload
    assert emp_stats["total_tickets"] <= data["total_tickets"]


def test_only_admin_can_delete(client):
    agent_token = login(client, "agent@test.dev", "agentpass1")["access_token"]
    admin_token = login(client, "admin@test.dev", "adminpass1")["access_token"]
    listing = client.get("/tickets", headers=auth_headers(admin_token)).json()
    ticket_id = listing["items"][-1]["id"]
    assert client.delete(
        f"/tickets/{ticket_id}", headers=auth_headers(agent_token)
    ).status_code == 403
    assert client.delete(
        f"/tickets/{ticket_id}", headers=auth_headers(admin_token)
    ).status_code == 204
