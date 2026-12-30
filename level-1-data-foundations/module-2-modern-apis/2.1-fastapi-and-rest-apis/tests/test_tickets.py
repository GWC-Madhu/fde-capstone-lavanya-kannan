from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import OperationalError

from app.database import get_session
from app.main import app

GOOD = {"title": "Cannot log in", "description": "Blank page", "customer_email": "a@example.com"}


# --- CRUD ---

def test_create_gives_201_and_the_defaults(client, agent):
    response = client.post("/tickets", json=GOOD, headers=agent)
    body = response.json()
    assert response.status_code == 201
    assert response.headers["Location"] == f"/tickets/{body['id']}"
    assert (body["status"], body["priority"], body["created_by"]) == ("open", "medium", "agent")
    assert body["created_at"].endswith("Z")


def test_read_one(client, agent, ticket):
    response = client.get(f"/tickets/{ticket['id']}", headers=agent)
    assert response.status_code == 200
    assert response.json() == ticket


def test_list_filters_and_pages(client, agent):
    for priority in ["low", "high", "high"]:
        client.post("/tickets", json={**GOOD, "priority": priority}, headers=agent)
    page = client.get("/tickets?priority=high&status=open&limit=1&offset=1", headers=agent).json()
    assert page["total"] == 2
    assert [item["id"] for item in page["items"]] == [2]


def test_empty_list_is_200(client, agent):
    response = client.get("/tickets", headers=agent)
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_patch_changes_only_what_was_sent(client, agent, ticket, monkeypatch):
    # A fixed time, so the test does not depend on how fast the computer is.
    later = datetime(2099, 1, 1, tzinfo=timezone.utc)
    monkeypatch.setattr("app.routers.tickets.utc_now", lambda: later)
    response = client.patch(f"/tickets/{ticket['id']}", json={"priority": "urgent"}, headers=agent)
    body = response.json()
    assert response.status_code == 200
    assert body["priority"] == "urgent"
    assert body["title"] == ticket["title"]
    assert body["created_at"] == ticket["created_at"]
    assert body["updated_at"] == "2099-01-01T00:00:00Z"


def test_closed_ticket_must_be_reopened_first(client, agent, ticket):
    path = f"/tickets/{ticket['id']}"
    client.patch(path, json={"status": "closed"}, headers=agent)
    assert client.patch(path, json={"title": "New title"}, headers=agent).status_code == 409
    assert client.patch(path, json={"status": "open"}, headers=agent).status_code == 200


def test_admin_deletes(client, agent, admin, ticket):
    path = f"/tickets/{ticket['id']}"
    response = client.delete(path, headers=admin)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(path, headers=agent).status_code == 404


def test_deleted_id_is_not_used_again(client, agent, admin, ticket):
    client.delete(f"/tickets/{ticket['id']}", headers=admin)
    new = client.post("/tickets", json=GOOD, headers=agent).json()
    assert new["id"] > ticket["id"]


# --- Who may do what ---

@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
@pytest.mark.parametrize("method, path", [
    ("GET", "/tickets"), ("POST", "/tickets"),
    ("GET", "/tickets/1"), ("PATCH", "/tickets/1"), ("DELETE", "/tickets/1"),
])
def test_every_ticket_route_needs_a_key(client, method, path, headers):
    assert client.request(method, path, headers=headers).status_code == 401


def test_agent_cannot_delete(client, agent, ticket):
    path = f"/tickets/{ticket['id']}"
    assert client.delete(path, headers=agent).status_code == 403
    assert client.get(path, headers=agent).status_code == 200


# --- Bad input ---

@pytest.mark.parametrize("change", [
    {"title": "  "},
    {"title": "x" * 201},
    {"customer_email": "not-an-email"},
    {"priority": "very high"},
    {"status": "closed"},      # a client cannot choose the status of a new ticket
    {"created_by": "admin"},   # or pretend to be someone else
])
def test_bad_new_ticket_is_422(client, agent, change):
    response = client.post("/tickets", json={**GOOD, **change}, headers=agent)
    assert response.status_code == 422


@pytest.mark.parametrize("change", [{}, {"title": None}, {"status": "done"}, {"id": 5}])
def test_bad_change_is_422(client, agent, ticket, change):
    response = client.patch(f"/tickets/{ticket['id']}", json=change, headers=agent)
    assert response.status_code == 422


@pytest.mark.parametrize("path", [
    "/tickets/abc", "/tickets/0", "/tickets/99999999999999999999",
    "/tickets?limit=0", "/tickets?limit=101", "/tickets?offset=-1", "/tickets?status=done",
])
def test_bad_url_is_422(client, agent, path):
    assert client.get(path, headers=agent).status_code == 422


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_missing_ticket_is_404(client, admin, method):
    body = {"title": "New title"} if method == "PATCH" else None
    assert client.request(method, "/tickets/99", json=body, headers=admin).status_code == 404


@pytest.mark.parametrize("body", [
    '{"title": NaN}',                 # not a real JSON value
    '{"title": "broken \\ud800 text"}',  # half of a character
    '{"broken \\ud800 field": 1}',
    '{not json',
])
def test_strange_body_is_422_and_not_500(client, agent, body):
    headers = {**agent, "Content-Type": "application/json"}
    assert client.post("/tickets", content=body, headers=headers).status_code == 422


def test_422_names_every_wrong_field_but_not_the_values(client, agent, caplog):
    body = {**GOOD, "customer_email": "private-text", "priority": "very high"}
    response = client.post("/tickets", json=body, headers=agent)
    fields = [problem["loc"][-1] for problem in response.json()["detail"]]
    assert fields == ["customer_email", "priority"]
    assert "private-text" not in response.text + caplog.text
    assert "customer_email" in caplog.text


# --- The app around the endpoints ---

def test_docs_show_no_defaults_for_patch(client):
    schema = client.get("/openapi.json").json()["components"]["schemas"]["TicketUpdate"]
    assert schema["minProperties"] == 1
    assert all("default" not in field for field in schema["properties"].values())


def test_health_needs_no_key(client):
    assert client.get("/health").status_code == 200


def test_health_is_503_when_the_database_is_down(client):
    class BrokenSession:
        def exec(self, query):
            raise OperationalError("SELECT 1", {}, Exception("no connection"))

    app.dependency_overrides[get_session] = BrokenSession
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503


def test_cors_allows_only_our_website(client):
    ours = client.get("/health", headers={"Origin": "http://localhost:3000"})
    other = client.get("/health", headers={"Origin": "http://other.example"})
    assert ours.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in other.headers


def test_unexpected_error_hides_the_details(client):
    def broken_session():
        raise RuntimeError("secret database address")

    app.dependency_overrides[get_session] = broken_session
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 500
    assert response.json() == {"detail": "Something went wrong"}
    assert response.headers["X-Request-ID"]
