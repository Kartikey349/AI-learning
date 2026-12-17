import re
import uuid
from typing import Any

import bcrypt
import psycopg
from psycopg.errors import UniqueViolation

from db import get_connection, init_db

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class AuthError(ValueError):
    pass


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_email(email: str) -> str:
    normalized = normalize_email(email)
    if not normalized:
        raise AuthError("Please enter your email address.")
    if len(normalized) > 254 or not EMAIL_RE.fullmatch(normalized):
        raise AuthError("Please enter a valid email address.")
    return normalized


def validate_password(password: str, confirm_password: str | None = None) -> None:
    if not isinstance(password, str) or len(password) < 8:
        raise AuthError("Password must be at least 8 characters long.")
    if len(password.encode("utf-8")) > 72:
        raise AuthError("Password must be at most 72 characters long.")
    if not any(ch.isalpha() for ch in password) or not any(
        ch.isdigit() for ch in password
    ):
        raise AuthError("Password must contain at least one letter and one number.")
    if confirm_password is not None and password != confirm_password:
        raise AuthError("Passwords do not match.")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=12)
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def signup_user(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> dict[str, Any]:
    full_name = (full_name or "").strip()
    if not full_name:
        raise AuthError("Please enter your full name.")
    if len(full_name) > 100:
        raise AuthError("Full name must be at most 100 characters long.")

    normalized_email = validate_email(email)
    validate_password(password, confirm_password)

    password_hash = hash_password(password)
    user_id = str(uuid.uuid4())

    try:
        init_db()
        with get_connection() as conn:
            row = conn.execute(
                """
                INSERT INTO users (user_id, full_name, email, password_hash)
                VALUES (%s, %s, %s, %s)
                RETURNING user_id::text AS user_id, full_name, email
                """,
                (user_id, full_name, normalized_email, password_hash),
            ).fetchone()
    except UniqueViolation:
        raise AuthError("An account with this email already exists.") from None
    except (psycopg.Error, RuntimeError):
        raise AuthError(
            "Authentication service is temporarily unavailable. Please try again."
        ) from None

    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
    }


def login_user(email: str, password: str) -> dict[str, Any]:
    normalized_email = normalize_email(email)
    if not normalized_email or not password:
        raise AuthError("Please enter your email and password.")

    try:
        init_db()
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT user_id::text AS user_id, full_name, email, password_hash
                FROM users
                WHERE LOWER(email) = %s
                """,
                (normalized_email,),
            ).fetchone()
    except (psycopg.Error, RuntimeError):
        raise AuthError(
            "Authentication service is temporarily unavailable. Please try again."
        ) from None

    if row is None or not verify_password(password, row["password_hash"]):
        raise AuthError("Invalid email or password.")

    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
    }
