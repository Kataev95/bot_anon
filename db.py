import aiosqlite
from config import DB_PATH

CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    nickname TEXT NOT NULL,
    in_room INTEGER NOT NULL DEFAULT 0
);
"""

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_USERS_TABLE)
        await db.commit()

async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT user_id, nickname, in_room FROM users WHERE user_id = ?",
            (user_id,),
        )
        row = await cur.fetchone()
        if not row:
            return None
        return {
            "user_id": row[0],
            "nickname": row[1],
            "in_room": bool(row[2]),
        }

async def create_or_update_user(
    user_id: int,
    nickname: str,
    in_room: bool = False,
):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO users (user_id, nickname, in_room)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                nickname = excluded.nickname,
                in_room = excluded.in_room
            """,
            (user_id, nickname, int(in_room)),
        )
        await db.commit()

async def set_in_room(user_id: int, in_room: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET in_room = ? WHERE user_id = ?",
            (int(in_room), user_id),
        )
        await db.commit()

async def get_room_members(exclude_user_id: int | None = None):
    query = "SELECT user_id, nickname FROM users WHERE in_room = 1"
    params = ()
    if exclude_user_id is not None:
        query += " AND user_id != ?"
        params = (exclude_user_id,)
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(query, params)
        rows = await cur.fetchall()
        return [{"user_id": r[0], "nickname": r[1]} for r in rows]

async def count_room_members():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users WHERE in_room = 1")
        row = await cur.fetchone()
        return row[0] if row else 0
