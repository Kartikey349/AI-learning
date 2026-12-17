import os
import threading
from contextlib import contextmanager
from typing import Iterator

from dotenv import load_dotenv
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv()

_pool: ConnectionPool | None = None
_pool_lock = threading.Lock()
_initialized = False
_init_lock = threading.Lock()


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Configure your Neon PostgreSQL connection string."
        )
    url = url.strip()
    if "sslmode=" not in url:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


def _get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                _pool = ConnectionPool(
                    conninfo=get_database_url(),
                    min_size=0,
                    max_size=10,
                    kwargs={
                        "autocommit": False,
                        "row_factory": dict_row,
                        "prepare_threshold": None,
                        "connect_timeout": 10,
                    },
                    check=ConnectionPool.check_connection,
                )
    return _pool


@contextmanager
def get_connection() -> Iterator[Connection]:
    pool = _get_pool()
    with pool.connection() as conn:
        yield conn


def init_db() -> None:
    global _initialized
    if _initialized:
        return

    with _init_lock:
        if _initialized:
            return

        with get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id UUID PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_idx
                ON users (LOWER(email))
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_threads (
                    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    thread_id TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    PRIMARY KEY (user_id, thread_id)
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS user_threads_user_id_idx
                ON user_threads (user_id)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    session_id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    token_hash TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    expires_at TIMESTAMPTZ NOT NULL,
                    revoked_at TIMESTAMPTZ
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS auth_sessions_user_id_idx
                ON auth_sessions (user_id)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS auth_sessions_expires_at_idx
                ON auth_sessions (expires_at)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_login_codes (
                    code_id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    code_hash TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    expires_at TIMESTAMPTZ NOT NULL,
                    used_at TIMESTAMPTZ
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS auth_login_codes_expires_at_idx
                ON auth_login_codes (expires_at)
                """
            )

        _initialized = True
