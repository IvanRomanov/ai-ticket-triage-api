from fastapi.testclient import TestClient

from app.main import create_app


def test_classifies_access_ticket():
    client = TestClient(create_app())
    response = client.post("/triage", json={
        "ticket_id": "T-1",
        "subject": "Cannot log in",
        "message": "I am locked out because my password reset link expired.",
    })
    assert response.status_code == 200
    assert response.json()["category"] == "access"
    assert response.json()["suggested_team"] == "Account Support"


def test_marks_security_breach_urgent():
    client = TestClient(create_app())
    response = client.post("/triage", json={
        "ticket_id": "T-2",
        "subject": "Possible security breach",
        "message": "We suspect a security breach and data loss.",
    })
    assert response.json()["priority"] == "urgent"


def test_validates_ticket_fields():
    client = TestClient(create_app())
    response = client.post("/triage", json={"ticket_id": "", "subject": "x", "message": "y"})
    assert response.status_code == 422
