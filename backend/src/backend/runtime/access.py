"""Password verification and revocable browser sessions for a single API worker."""

from collections import deque
from hashlib import scrypt
import hmac
from math import ceil
import re
import secrets
from threading import Lock
from time import monotonic

from .errors import AppError


def _derive(password: str, salt: bytes) -> bytes:
    # Fixed cost, 16 MiB per check. Never take memory/cost parameters from a request.
    return scrypt(password.encode(), salt=salt, n=2**14, r=8, p=5, dklen=32)


def hash_password(password: str) -> str:
    if not 15 <= len(password) <= 128 or password.strip() != password:
        raise ValueError("Use 15–128 characters without leading or trailing spaces")
    salt = secrets.token_bytes(16)
    return f"scrypt-v1:{salt.hex()}:{_derive(password, salt).hex()}"


def _parse(value: str) -> tuple[bytes, bytes]:
    if not re.fullmatch(r"scrypt-v1:[0-9a-f]{32}:[0-9a-f]{64}", value):
        raise ValueError("Invalid password hash. Generate both values with scripts/password_hashes.py")
    _, salt, digest = value.split(":")
    return bytes.fromhex(salt), bytes.fromhex(digest)


class LoginLimited(AppError):
    def __init__(self, seconds):
        self.retry_after = max(1, ceil(seconds))
        super().__init__("login_limited", f"Thử lại sau {self.retry_after} giây.", 429)


class Access:
    MAX_SESSIONS = 512
    WINDOW = 300

    def __init__(self, settings):
        self.settings = settings
        self._sessions: dict[str, tuple[str, float]] = {}
        self._lock = Lock()
        # Limit simultaneous CPU/memory use. Session checks don't wait on the password KDF.
        self._login = Lock()
        self._failures: deque[tuple[float, str]] = deque()
        self._passwords = None
        if settings.admin_password_hash or settings.kiosk_password_hash:
            if not settings.admin_key or not settings.kiosk_key:
                raise ValueError("Password login requires both API keys")
            self._passwords = (_parse(settings.admin_password_hash), _parse(settings.kiosk_password_hash))
            if self._passwords[0] == self._passwords[1]:
                raise ValueError("Admin and kiosk must have different passwords")

    def _key_role(self, token: str) -> str | None:
        if not self.settings.admin_key:
            return "admin"
        if hmac.compare_digest(token.encode(), self.settings.admin_key.encode()):
            return "admin"
        if self.settings.kiosk_key and hmac.compare_digest(token.encode(), self.settings.kiosk_key.encode()):
            return "kiosk"
        return None

    def role(self, token: str) -> str:
        direct = self._key_role(token)
        if direct:
            return direct
        with self._lock:
            session = self._sessions.get(token)
            if session and monotonic() < session[1]:
                return session[0]
            self._sessions.pop(token, None)
        raise AppError("authentication_required", "Phiên truy cập không hợp lệ hoặc đã hết hạn.", 401)

    def _password_role(self, password: str) -> str | None:
        if self._passwords is None:
            # Legacy installations may still exchange their original access key for a session.
            return self._key_role(password)
        admin, kiosk = (
            hmac.compare_digest(_derive(password, salt), expected) for salt, expected in self._passwords
        )
        if admin == kiosk:  # Also reject an accidental identical password with two different salts.
            return None
        return "admin" if admin else "kiosk"

    def login(self, password: str, client: str) -> dict:
        if not self.settings.admin_key:
            raise AppError("login_disabled", "Trạm chưa bật xác thực.", 403)
        if not self._login.acquire(blocking=False):
            raise LoginLimited(2)
        try:
            now = monotonic()
            while self._failures and self._failures[0][0] <= now - self.WINDOW:
                self._failures.popleft()
            recent = [stamp for stamp, ip in self._failures if ip == client]
            if len(recent) >= 5:
                raise LoginLimited(recent[0] + self.WINDOW - now)
            # Global budget in addition to the client limit. Bound state even across many clients.
            if len(self._failures) >= 30:
                raise LoginLimited(self._failures[0][0] + self.WINDOW - now)
            role = self._password_role(password)
            if not role:
                self._failures.append((now, client))
                raise AppError("invalid_login", "Mật khẩu hoặc mã truy cập không đúng.", 401)
            ttl = (12 if role == "admin" else 24) * 3600
            token = secrets.token_urlsafe(32)
            with self._lock:
                self._sessions = {k: v for k, v in self._sessions.items() if v[1] > now}
                if len(self._sessions) >= self.MAX_SESSIONS:
                    raise AppError("session_limit", "Đã đạt giới hạn phiên truy cập.", 503)
                self._sessions[token] = (role, now + ttl)
            return {"role": role, "authentication_required": True, "token": token, "expires_in": ttl}
        finally:
            self._login.release()

    def revoke(self, token: str):
        with self._lock:
            self._sessions.pop(token, None)
