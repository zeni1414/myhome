import hashlib
import hmac
import secrets
import threading
import time
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import Header, HTTPException, Request

from app.config import get_settings

_hasher = PasswordHasher()
# 설정이 없으면 실행할 때마다 임의 값을 쓴다(재시작하면 관리자 로그인과 공감 기록 비교가 초기화된다).
_fallback_salt = secrets.token_hex(32)
_fallback_jwt = secrets.token_hex(32)


class RateLimiter:
    """서버 메모리에 기록하는 간단한 횟수 제한."""

    def __init__(self):
        self._events: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def count(self, key: str, window: float) -> int:
        with self._lock:
            since = time.monotonic() - window
            events = [t for t in self._events.get(key, []) if t > since]
            if events:
                self._events[key] = events
            else:
                self._events.pop(key, None)
            return len(events)

    def add(self, key: str) -> None:
        with self._lock:
            if len(self._events) > 10000:
                self._events.clear()
            self._events.setdefault(key, []).append(time.monotonic())

    def throttle(self, key: str, window: float, limit: int = 1, message: str = "잠시 후 다시 시도해 주세요.") -> None:
        if self.count(key, window) >= limit:
            raise HTTPException(429, message)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


limiter = RateLimiter()
FAIL_WINDOW, FAIL_LIMIT = 600, 5


def hash_ip(request: Request, extra: str = "") -> str:
    salt = get_settings().ip_hash_salt or _fallback_salt
    ip = request.client.host if request.client else ""
    return hmac.new(salt.encode(), f"{ip}|{extra}".encode(), hashlib.sha256).hexdigest()


def hash_password(password: str) -> str:
    if not 4 <= len(password) <= 100:
        raise HTTPException(422, "비밀번호는 4자 이상 100자 이하로 입력해 주세요.")
    return _hasher.hash(password)


def check_password(request: Request, target: str, password: str, password_hash: str) -> None:
    """5번 틀리면 10분 동안 막는다."""
    key = f"fail:{target}:{hash_ip(request)}"
    limiter.throttle(key, FAIL_WINDOW, FAIL_LIMIT, "비밀번호를 여러 번 틀렸습니다. 10분 뒤에 다시 시도해 주세요.")
    try:
        _hasher.verify(password_hash, password[:100])
    except (Argon2Error, InvalidHashError):
        limiter.add(key)
        raise HTTPException(403, "비밀번호가 맞지 않습니다.") from None


def admin_login(request: Request, password: str) -> str:
    expected = get_settings().admin_password
    if not expected:
        raise HTTPException(503, "서버에 ADMIN_PASSWORD가 설정되어 있지 않습니다.")
    key = f"fail:admin:{hash_ip(request)}"
    limiter.throttle(key, FAIL_WINDOW, FAIL_LIMIT, "비밀번호를 여러 번 틀렸습니다. 10분 뒤에 다시 시도해 주세요.")
    if not hmac.compare_digest(password.encode(), expected.encode()):
        limiter.add(key)
        raise HTTPException(403, "비밀번호가 맞지 않습니다.")
    payload = {"sub": "admin", "exp": datetime.now(UTC) + timedelta(hours=2)}
    return jwt.encode(payload, get_settings().jwt_secret or _fallback_jwt, algorithm="HS256")


def require_admin(authorization: str = Header("")) -> None:
    token = authorization.removeprefix("Bearer ")
    try:
        data = jwt.decode(token, get_settings().jwt_secret or _fallback_jwt, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "관리자 로그인이 필요합니다.") from None
    if data.get("sub") != "admin":
        raise HTTPException(401, "관리자 로그인이 필요합니다.")
