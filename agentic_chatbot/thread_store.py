from db import get_connection, init_db


def add_user_thread(user_id: str, thread_id: str) -> None:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_threads (user_id, thread_id)
            VALUES (%s, %s)
            ON CONFLICT (user_id, thread_id) DO NOTHING
            """,
            (user_id, thread_id),
        )


def list_user_threads(user_id: str) -> list[str]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT thread_id
            FROM user_threads
            WHERE user_id = %s
            ORDER BY created_at ASC
            """,
            (user_id,),
        ).fetchall()
    return [row["thread_id"] for row in rows]


def user_owns_thread(user_id: str, thread_id: str) -> bool:
    if not user_id or not thread_id:
        return False
    init_db()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM user_threads
            WHERE user_id = %s AND thread_id = %s
            """,
            (user_id, thread_id),
        ).fetchone()
    return row is not None


def remove_user_thread(user_id: str, thread_id: str) -> None:
    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            DELETE FROM user_threads
            WHERE user_id = %s AND thread_id = %s
            """,
            (user_id, thread_id),
        )
