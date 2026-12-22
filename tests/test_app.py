import pytest
from app import app, init_db, get_db, decrypt_phone, _ATTEMPTS


@pytest.fixture

def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("FERNET_KEY", "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        DATABASE=str(db_path),
        SECRET_KEY="pytest-only-secret-key-not-for-production",
    )
    app.config["DATABASE"] = str(db_path)
    _ATTEMPTS.clear()
    init_db()
    with app.test_client() as test_client:
        yield test_client
    _ATTEMPTS.clear()


def register(c, email="student@example.com", name="Test Student", phone=""):
    return c.post(
        "/register",
        data={"name": name, "email": email, "password": "StrongPass123", "phone": phone},
        follow_redirects=True,
    )


def login(c, email="student@example.com", password="StrongPass123"):
    return c.post("/login", data={"email": email, "password": password}, follow_redirects=True)


def test_security_headers(client):
    response = client.get("/login")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response.headers
    assert response.headers["Cache-Control"] == "no-store"


def test_events_requires_login(client):
    response = client.get("/events")
    assert response.status_code == 302
    assert "/login" in response.location


def test_student_cannot_access_admin(client):
    register(client)
    login(client)
    response = client.get("/admin")
    assert response.status_code == 403
    assert b"permission" in response.data.lower()


def test_user_only_sees_own_bookings(client):
    register(client, "first@example.com", "First Student")
    login(client, "first@example.com")
    db = get_db()
    event_id = db.execute("SELECT id FROM events ORDER BY id LIMIT 1").fetchone()[0]
    db.execute("INSERT INTO registrations(user_id,event_id) VALUES(?,?)", (1, event_id))
    db.commit()
    db.close()

    client.post("/logout")
    register(client, "second@example.com", "Second Student")
    login(client, "second@example.com")
    response = client.get("/bookings")
    assert response.status_code == 200
    assert b"Technology Workshop" not in response.data


def test_logout_clears_session(client):
    register(client)
    login(client)
    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200
    assert client.get("/events").status_code == 302


def test_duplicate_booking_is_rejected(client):
    register(client)
    login(client)
    db = get_db()
    event_id = db.execute("SELECT id FROM events ORDER BY id LIMIT 1").fetchone()[0]
    db.close()
    first = client.post(f"/book/{event_id}", follow_redirects=True)
    second = client.post(f"/book/{event_id}", follow_redirects=True)
    assert b"successfully booked" in first.data
    assert b"already booked" in second.data


def test_login_rate_limit_blocks_sixth_failed_attempt(client):
    for _ in range(5):
        response = client.post(
            "/login",
            data={"email": "missing@example.com", "password": "WrongPass123"},
            environ_base={"REMOTE_ADDR": "198.51.100.25"},
        )
        assert response.status_code == 302
    blocked = client.post(
        "/login",
        data={"email": "missing@example.com", "password": "WrongPass123"},
        environ_base={"REMOTE_ADDR": "198.51.100.25"},
    )
    assert blocked.status_code == 429


def test_phone_number_is_encrypted_in_database(client):
    register(client, "phone@example.com", "Phone Test", "07501234567")
    db = get_db()
    stored = db.execute("SELECT phone_encrypted FROM users WHERE email=?", ("phone@example.com",)).fetchone()[0]
    db.close()
    assert stored
    assert stored != "07501234567"
    assert decrypt_phone(stored) == "07501234567"


def test_invalid_registration_name_is_rejected(client):
    response = client.post(
        "/register",
        data={"name": "Student123", "email": "badname@example.com", "password": "StrongPass123"},
        follow_redirects=True,
    )
    assert b"Use 2" in response.data
