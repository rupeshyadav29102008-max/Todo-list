import pytest
import app as flask_module
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Redirect USERS_FILE to a temporary test file so real users.json is untouched
    test_users = tmp_path / "users.json"
    monkeypatch.setattr(flask_module, "USERS_FILE", test_users)

    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_unauthenticated_redirect_to_login(client):
    """Test 1: Visiting '/' without logging in redirects to '/login'."""
    res = client.get("/")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_register_validation_rejects_invalid_input(client):
    """Test 2: Rejects short User ID (<3 chars) or short password (<6 chars)."""
    res_bad_user = client.post("/api/register", json={"user_id": "ab", "password": "password123"})
    assert res_bad_user.status_code == 400

    res_bad_pw = client.post("/api/register", json={"user_id": "rupesh", "password": "123"})
    assert res_bad_pw.status_code == 400


def test_register_and_me_session(client):
    """Test 3: Valid registration creates user session and returns user_id from /api/me."""
    reg = client.post("/api/register", json={"user_id": "rupesh_01", "password": "secret123"})
    assert reg.status_code == 200
    assert reg.get_json()["user_id"] == "rupesh_01"

    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.get_json()["user_id"] == "rupesh_01"


def test_duplicate_user_rejected(client):
    """Test 4: Registering an existing User ID (case-insensitive) returns 409 Conflict."""
    client.post("/api/register", json={"user_id": "Namandeep", "password": "secret123"})
    dup = client.post("/api/register", json={"user_id": "namandeep", "password": "secret123"})
    assert dup.status_code == 409


def test_logout_and_login_flow(client):
    """Test 5: Logout clears session, and valid credentials log back in."""
    client.post("/api/register", json={"user_id": "testuser", "password": "password123"})
    client.post("/api/logout")

    assert client.get("/api/me").status_code == 401

    bad_login = client.post("/api/login", json={"user_id": "testuser", "password": "wrongpassword"})
    assert bad_login.status_code == 401

    good_login = client.post("/api/login", json={"user_id": "testuser", "password": "password123"})
    assert good_login.status_code == 200
    assert good_login.get_json()["user_id"] == "testuser"
