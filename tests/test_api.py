from datetime import date, timedelta

from fastapi.testclient import TestClient

from server.main import app
from server.seed import seed_drugs

seed_drugs()
client = TestClient(app)


def login_as(email):
    # Make a user and log in. Returns the header that protected routes need.
    client.post("/signup", json={"name": "Test", "email": email, "password": "pw123"})
    response = client.post("/login", json={"email": email, "password": "pw123"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_login_wrong_password():
    login_as("a@test.com")
    response = client.post("/login", json={"email": "a@test.com", "password": "wrong"})
    assert response.status_code == 401


def test_protected_route_needs_token():
    assert client.get("/my-medications").status_code in (401, 403)
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/my-medications", headers=bad).status_code == 401


def test_full_flow_scan_add_take_remove():
    headers = login_as("b@test.com")

    # Scan a tag that is not in my list yet
    scan = client.get("/scan/NFC-001", headers=headers).json()
    assert scan["drug"]["name"] == "Paracetamol"
    assert scan["my_medication_id"] is None

    # Add it, expiring in 10 days
    expiry = (date.today() + timedelta(days=10)).isoformat()
    response = client.post("/my-medications", headers=headers,
                           json={"nfc_code": "NFC-001", "expiry_date": expiry})
    assert response.status_code == 201
    med_id = response.json()["id"]

    # Adding the same drug again is refused
    again = client.post("/my-medications", headers=headers,
                        json={"nfc_code": "NFC-001", "expiry_date": expiry})
    assert again.status_code == 400

    # Scanning again now says it is in my list
    assert client.get("/scan/NFC-001", headers=headers).json()["my_medication_id"] == med_id

    # "I took it"
    assert client.post(f"/my-medications/{med_id}/take", headers=headers).status_code == 201
    meds = client.get("/my-medications", headers=headers).json()
    assert meds[0]["last_taken"] is not None

    # Expires in 10 days -> shows an alert
    alerts = client.get("/alerts/expiry", headers=headers).json()
    assert alerts[0]["days_left"] == 10

    # Remove it
    assert client.delete(f"/my-medications/{med_id}", headers=headers).status_code == 200
    assert client.get("/my-medications", headers=headers).json() == []

    # History, newest first
    actions = [h["action"] for h in client.get("/history", headers=headers).json()]
    assert actions == ["removed", "took", "added"]


def test_cannot_touch_another_users_medication():
    owner = login_as("c@test.com")
    expiry = (date.today() + timedelta(days=100)).isoformat()
    med_id = client.post("/my-medications", headers=owner,
                         json={"nfc_code": "NFC-002", "expiry_date": expiry}).json()["id"]

    stranger = login_as("d@test.com")
    assert client.post(f"/my-medications/{med_id}/take", headers=stranger).status_code == 404
    assert client.delete(f"/my-medications/{med_id}", headers=stranger).status_code == 404


def test_unknown_tag():
    headers = login_as("e@test.com")
    assert client.get("/scan/NFC-999", headers=headers).status_code == 404
