import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import Header, HTTPException, Request

from app.config import get_settings
from app.db import ago_iso, now_iso

# Workers는 메모리와 계산 시간이 적어 OWASP가 권하는 최소 설정(19MB, 2회)을 쓴다.
# 예전 설정으로 만든 비밀번호도 해시에 설정값이 들어 있어 그대로 확인된다.
_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

FAIL_WINDOW, FAIL_LIMIT = 600, 5


def _secret(value: str) -> str:
    # Workers는 시작할 때 난수를 만들 수 없어 처음 쓸 때 만든다.
    if value:
        return value
    global _fallback
    _fallback = _fallback or secrets.token_hex(32)
    return _fallback


_fallback = ""


# Workers는 여러 곳에서 나뉘어 실행되므로 횟수는 메모리가 아니라 DB에 기록한다.
async def throttle(db, key: str, window: int, limit: int = 1, message: str = "잠시 후 다시 시도해 주세요.") -> None:
    count = await db.count("rate_events", [("key", "eq", key), ("created_at", "gte", ago_iso(seconds=window))])
    if count >= limit:
        raise HTTPException(429, message)


async def record(db, key: str) -> None:
    await db.insert("rate_events", {"key": key, "created_at": now_iso()})


def hash_ip(request: Request, extra: str = "") -> str:
    salt = _secret(get_settings().ip_hash_salt)
    # Cloudflare는 방문자의 실제 주소를 cf-connecting-ip에 넣어 준다.
    ip = request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "")
    return hmac.new(salt.encode(), f"{ip}|{extra}".encode(), hashlib.sha256).hexdigest()


def hash_password(password: str) -> str:
    if not 4 <= len(password) <= 100:
        raise HTTPException(422, "비밀번호는 4자 이상 100자 이하로 입력해 주세요.")
    return _hasher.hash(password)


async def check_password(db, request: Request, target: str, password: str, password_hash: str) -> None:
    """5번 틀리면 10분 동안 막는다."""
    key = f"fail:{target}:{hash_ip(request)}"
    await throttle(db, key, FAIL_WINDOW, FAIL_LIMIT, "비밀번호를 여러 번 틀렸습니다. 10분 뒤에 다시 시도해 주세요.")
    try:
        _hasher.verify(password_hash, password[:100])
    except (Argon2Error, InvalidHashError):
        await record(db, key)
        raise HTTPException(403, "비밀번호가 맞지 않습니다.") from None


async def admin_login(db, request: Request, password: str) -> str:
    expected = get_settings().admin_password
    if not expected:
        raise HTTPException(503, "서버에 ADMIN_PASSWORD가 설정되어 있지 않습니다.")
    key = f"fail:admin:{hash_ip(request)}"
    await throttle(db, key, FAIL_WINDOW, FAIL_LIMIT, "비밀번호를 여러 번 틀렸습니다. 10분 뒤에 다시 시도해 주세요.")
    if not hmac.compare_digest(password.encode(), expected.encode()):
        await record(db, key)
        raise HTTPException(403, "비밀번호가 맞지 않습니다.")
    payload = {"sub": "admin", "exp": datetime.now(UTC) + timedelta(hours=2)}
    return jwt.encode(payload, _secret(get_settings().jwt_secret), algorithm="HS256")


async def require_admin(authorization: str = Header("")) -> None:
    token = authorization.removeprefix("Bearer ")
    try:
        data = jwt.decode(token, _secret(get_settings().jwt_secret), algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "관리자 로그인이 필요합니다.") from None
    if data.get("sub") != "admin":
        raise HTTPException(401, "관리자 로그인이 필요합니다.")
