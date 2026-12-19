from typing import Optional

from bot.database.db import get_connection


async def upsert_user(
    user_id: int,
    username: Optional[str],
    full_name: Optional[str],
    client_name: Optional[str] = None,
) -> None:
    conn = await get_connection()
    try:
        await conn.execute(
            """
            INSERT INTO users (user_id, username, full_name, client_name)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name,
                client_name = COALESCE(excluded.client_name, users.client_name),
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, username, full_name, client_name),
        )
        await conn.commit()
    finally:
        await conn.close()


async def save_request(
    user_id: int,
    branch: str,
    master_name: Optional[str] = None,
    is_returning: Optional[bool] = None,
    hair_history: Optional[str] = None,
    photos_count: int = 0,
) -> int:
    conn = await get_connection()
    try:
        returning_val = None if is_returning is None else int(is_returning)
        cursor = await conn.execute(
            """
            INSERT INTO requests (user_id, branch, master_name, is_returning, hair_history, photos_count)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, branch, master_name, returning_val, hair_history, photos_count),
        )
        await conn.commit()
        return cursor.lastrowid
    finally:
        await conn.close()


async def get_recent_requests(limit: int = 10) -> list[dict]:
    conn = await get_connection()
    try:
        cursor = await conn.execute(
            """
            SELECT r.id, r.user_id, r.branch, r.master_name, r.is_returning,
                   r.hair_history, r.photos_count, r.created_at,
                   u.username, u.full_name, u.client_name
            FROM requests r
            LEFT JOIN users u ON u.user_id = r.user_id
            ORDER BY r.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def get_custom_text(key: str) -> Optional[str]:
    conn = await get_connection()
    try:
        cursor = await conn.execute("SELECT value FROM bot_texts WHERE key = ?", (key,))
        row = await cursor.fetchone()
        return row["value"] if row else None
    finally:
        await conn.close()


async def set_custom_text(key: str, value: str) -> None:
    conn = await get_connection()
    try:
        await conn.execute(
            """
            INSERT INTO bot_texts (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = CURRENT_TIMESTAMP
            """,
            (key, value),
        )
        await conn.commit()
    finally:
        await conn.close()


async def get_recent_request_for_user(
    user_id: int,
    branch: str,
    within_hours: int = 12,
) -> Optional[dict]:
    """Возвращает последнюю заявку пользователя по данной ветке за указанное число часов."""
    conn = await get_connection()
    try:
        cursor = await conn.execute(
            """
            SELECT id, user_id, branch, master_name, is_returning,
                   hair_history, photos_count, created_at
            FROM requests
            WHERE user_id = ? AND branch = ?
              AND created_at >= datetime('now', ?)
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, branch, f"-{within_hours} hours"),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await conn.close()


async def get_user_full_name(user_id: int) -> Optional[str]:
    """Возвращает полное имя пользователя из БД по user_id."""
    conn = await get_connection()
    try:
        cursor = await conn.execute(
            "SELECT full_name FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return row["full_name"] if row else None
    finally:
        await conn.close()
