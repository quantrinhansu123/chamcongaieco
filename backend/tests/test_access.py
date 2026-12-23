from dataclasses import replace
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from backend.runtime.access import Access, LoginLimited, hash_password
from backend.runtime.app import create_app
from backend.runtime.errors import AppError
from backend.runtime.settings import Settings
from test_runtime import FakeVision

ADMIN = "synthetic manager pass"
KIOSK = "synthetic station pass"


@pytest.fixture(scope="module")
def protected():
    return Settings(
        environment="production", admin_key="a" * 40, kiosk_key="b" * 40,
        admin_password_hash=hash_password(ADMIN), kiosk_password_hash=hash_password(KIOSK),
    )


@pytest.fixture
def client(tmp_path, protected):
    with TestClient(create_app(replace(protected, data_dir=tmp_path), vision=FakeVision())) as c:
        yield c


def bearer(value):
    return {"Authorization": "Bearer " + value}


def test_password_login_permissions_and_revoke_open_socket(client, protected):
    assert client.get("/api/session").status_code == 401
    assert client.get("/api/session", headers=bearer(ADMIN)).status_code == 401
    assert client.get("/api/session", headers=bearer(protected.admin_key)).json()["role"] == "admin"
    assert client.post("/api/session", json={"password": protected.admin_key}).status_code == 401
    for password, role, code in [(ADMIN, "admin", 200), (KIOSK, "kiosk", 403)]:
        response = client.post("/api/session", json={"password": password, "role": "admin"})
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert all(x not in response.text for x in (
            password, protected.admin_key, protected.kiosk_key, protected.admin_password_hash, protected.kiosk_password_hash,
        ))
        data = response.json()
        assert data["role"] == role and data["authentication_required"]
        assert data["expires_in"] == (12 if role == "admin" else 24) * 3600
        token = data["token"]
        assert len(token) >= 32
        assert client.get("/api/session", headers=bearer(token)).json()["role"] == role
        assert client.get("/api/enrollment/policy", headers=bearer(token)).status_code == code
        assert client.get("/api/employees", headers=bearer(token)).status_code == 200
        with client.websocket_connect("/api/ws/kiosk") as ws:
            ws.send_json({"type": "config", "token": token})
            assert ws.receive_json()["type"] == "ready"
            assert client.delete("/api/session", headers=bearer(token)).status_code == 204
            assert client.get("/api/employees", headers=bearer(token)).status_code == 401
            ws.send_bytes(b"must check access before image decoding")
            assert ws.receive_json()["code"] == "authentication_required"


def test_wrong_password_limits_are_independent_from_existing_sessions(client, protected):
    with patch("backend.runtime.access.monotonic", return_value=100):
        for i in range(5):
            reply = client.post("/api/session", json={"password": "invalid-synthetic-input"},
                                headers={"X-Forwarded-For": f"192.0.2.{i}"})
            assert reply.status_code == 401 and "invalid-synthetic-input" not in reply.text
        blocked = client.post("/api/session", json={"password": ADMIN})
        assert blocked.status_code == 429 and blocked.headers["Retry-After"] == "300"
        assert client.get("/api/session", headers=bearer(protected.kiosk_key)).status_code == 200
    with patch("backend.runtime.access.monotonic", return_value=401):
        assert client.post("/api/session", json={"password": ADMIN}).status_code == 200


def test_bad_bodies_never_echo_inputs(client):
    for body, status in [("some-secret", 400), ({"password": ["some-secret"]}, 400),
                         ({"password": "some-secret" * 220}, 413)]:
        reply = client.post("/api/session", json=body)
        assert reply.status_code == status and "some-secret" not in reply.text
    assert client.post("/api/session", data={"password": "some-secret"}).status_code == 415


def test_old_config_exchanges_key_and_expires(protected):
    auth = Access(replace(protected, admin_password_hash="", kiosk_password_hash=""))
    with patch("backend.runtime.access.monotonic", return_value=1):
        a = auth.login(protected.admin_key, "one")
        b = auth.login(protected.kiosk_key, "one")
        assert a["token"] != protected.admin_key and b["token"] != protected.kiosk_key
    with patch("backend.runtime.access.monotonic", return_value=1 + a["expires_in"]):
        with pytest.raises(AppError):
            auth.role(a["token"])
        assert auth.role(b["token"]) == "kiosk"
    with patch("backend.runtime.access.monotonic", return_value=1 + b["expires_in"]):
        with pytest.raises(AppError):
            auth.role(b["token"])


def test_incomplete_config_and_duplicate_password_fail_closed(protected):
    for wrong in ("", "not-a-hash", protected.admin_password_hash):
        with pytest.raises(ValueError):
            Access(replace(protected, kiosk_password_hash=wrong))
    with pytest.raises(ValueError):
        hash_password("too short")
    with pytest.raises(AppError):
        Access(replace(protected, kiosk_password_hash=hash_password(ADMIN))).login(ADMIN, "one")


def test_global_limit_is_bounded(protected):
    auth = Access(replace(protected, admin_password_hash="", kiosk_password_hash=""))
    for i in range(30):
        with pytest.raises(AppError) as caught:
            auth.login("wrong", str(i))
        assert caught.value.status == 401
    with pytest.raises(LoginLimited):
        auth.login("wrong", "another")
