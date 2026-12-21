import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

from fastapi import HTTPException, Request

TEACHERS_FILE = Path(__file__).with_name("teachers.json")
SESSION_COOKIE = "teacher_session"
SESSION_TTL_SECONDS = 8 * 60 * 60
PASSWORD_HASH_ITERATIONS = 310_000
SESSION_SECRET = (
    os.environ.get("SESSION_SECRET") or secrets.token_hex(32)
).encode("utf-8")


def load_teachers(path: Path = TEACHERS_FILE) -> dict[str, str]:
    try:
        teachers = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Unable to read teacher credentials from {path}") from error

    if not isinstance(teachers, dict) or any(
        not isinstance(username, str) or not isinstance(password_hash, str)
        for username, password_hash in teachers.items()
    ):
        raise RuntimeError(f"Teacher credentials in {path} must be a JSON object")

    return teachers


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return (
        f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}"
        f"${salt.hex()}${password_hash.hex()}"
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, expected_hash = encoded_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (AttributeError, TypeError, ValueError):
        return False

    return hmac.compare_digest(password_hash.hex(), expected_hash)


def authenticate_teacher(username: str, password: str) -> bool:
    password_hash = load_teachers().get(username)
    return password_hash is not None and verify_password(password, password_hash)


def _encode_payload(payload: bytes) -> str:
    return base64.urlsafe_b64encode(payload).rstrip(b"=").decode("ascii")


def create_session_token(username: str, now: int | None = None) -> str:
    current_time = int(time.time()) if now is None else now
    payload = json.dumps(
        {"username": username, "expires": current_time + SESSION_TTL_SECONDS},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded_payload = _encode_payload(payload)
    signature = hmac.new(
        SESSION_SECRET, encoded_payload.encode("ascii"), hashlib.sha256
    ).hexdigest()
    return f"{encoded_payload}.{signature}"


def get_teacher_from_token(token: str | None, now: int | None = None) -> str | None:
    if not token:
        return None

    try:
        encoded_payload, signature = token.split(".", 1)
        expected_signature = hmac.new(
            SESSION_SECRET, encoded_payload.encode("ascii"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_signature):
            return None

        payload_bytes = base64.urlsafe_b64decode(
            encoded_payload + "=" * (-len(encoded_payload) % 4)
        )
        payload = json.loads(payload_bytes.decode("utf-8"))
        username = payload["username"]
        expires = payload["expires"]
        current_time = int(time.time()) if now is None else now
    except (
        KeyError,
        TypeError,
        ValueError,
        UnicodeDecodeError,
        binascii.Error,
        json.JSONDecodeError,
    ):
        return None

    if not isinstance(username, str) or not isinstance(expires, int):
        return None
    if expires <= current_time or username not in load_teachers():
        return None
    return username


def require_teacher(request: Request) -> str:
    username = get_teacher_from_token(request.cookies.get(SESSION_COOKIE))
    if username is None:
        raise HTTPException(status_code=401, detail="Teacher login required")
    return username
