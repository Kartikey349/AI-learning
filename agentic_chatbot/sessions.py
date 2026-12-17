import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import psycopg

from db import get_connection, init_db

SESSION_COOKIE_NAME = "agentic_chatbot_session"
LOGIN_CODE_TTL_SECONDS = 120


def hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate_token(num_bytes: int = 48) -> str:
    return secrets.token_urlsafe(num_bytes)


def get_session_ttl_seconds() -> int:
    raw = os.getenv("AUTH_SESSION_TTL_DAYS", "7")
    try:
        days = int(raw)
    except (TypeError, ValueError):
        days = 7
    days = max(1, min(days, 90))
    return days * 24 * 60 * 60


def create_login_exchange(user_id: str) -> str:
    init_db()
    code = generate_token(32)
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=LOGIN_CODE_TTL_SECONDS
    )

    with get_connection() as conn:
        conn.execute(
            """
            DELETE FROM auth_login_codes
            WHERE expires_at < NOW() - INTERVAL '1 day'
               OR used_at IS NOT NULL
            """
        )
        conn.execute(
            """
            INSERT INTO auth_login_codes (code_id, user_id, code_hash, expires_at)
            VALUES (%s, %s, %s, %s)
            """,
            (
                str(uuid.uuid4()),
                user_id,
                hash_secret(code),
                expires_at,
            ),
        )

    return code


def exchange_login_code(code: str) -> str | None:
    if not code or not isinstance(code, str) or len(code) > 512:
        return None

    init_db()
    code_hash = hash_secret(code)
    raw_token = generate_token(48)
    token_hash = hash_secret(raw_token)
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=get_session_ttl_seconds()
    )

    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                UPDATE auth_login_codes
                SET used_at = NOW()
                WHERE code_hash = %s
                  AND used_at IS NULL
                  AND expires_at > NOW()
                RETURNING user_id::text AS user_id
                """,
                (code_hash,),
            ).fetchone()

            if row is None:
                return None

            conn.execute(
                """
                INSERT INTO auth_sessions (
                    session_id,
                    user_id,
                    token_hash,
                    expires_at
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    str(uuid.uuid4()),
                    row["user_id"],
                    token_hash,
                    expires_at,
                ),
            )
    except psycopg.Error:
        return None

    return raw_token


def validate_session_token(token: str) -> dict[str, Any] | None:
    if not token or not isinstance(token, str) or len(token) > 1024:
        return None

    init_db()
    token_hash = hash_secret(token.strip())

    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                UPDATE auth_sessions AS s
                SET last_seen_at = NOW()
                FROM users AS u
                WHERE s.token_hash = %s
                  AND s.user_id = u.user_id
                  AND s.revoked_at IS NULL
                  AND s.expires_at > NOW()
                RETURNING u.user_id::text AS user_id, u.full_name, u.email
                """,
                (token_hash,),
            ).fetchone()
    except psycopg.Error:
        return None

    if row is None:
        return None

    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
    }


def revoke_session_token(token: str) -> None:
    if not token or not isinstance(token, str) or len(token) > 1024:
        return

    init_db()
    token_hash = hash_secret(token.strip())

    try:
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = NOW()
                WHERE token_hash = %s
                  AND revoked_at IS NULL
                """,
                (token_hash,),
            )
    except psycopg.Error:
        return


def get_session_token_from_cookie() -> str | None:
    try:
        import streamlit as st

        cookies = st.context.cookies
        token = cookies.get(SESSION_COOKIE_NAME)
    except Exception:
        return None

    if isinstance(token, str) and token:
        return token
    return None
