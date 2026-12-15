import aiosqlite

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "musicbot.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("PRAGMA busy_timeout = 5000")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                track_id TEXT NOT NULL,
                name TEXT NOT NULL,
                artist TEXT NOT NULL,
                album TEXT,
                duration TEXT,
                release_date TEXT,
                yandex_url TEXT,
                UNIQUE(user_id, track_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                user_id INTEGER PRIMARY KEY,
                results_limit INTEGER NOT NULL DEFAULT 5
                    CHECK (results_limit IN (3, 5, 10))
            )
        """)

        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_favorites_user_id
            ON favorites(user_id)
        """)

        await db.commit()


async def add_favorite(user_id: int, track_data: dict) -> bool:
    track_id = track_data.get("track_id", track_data.get("id"))

    if track_id is None:
        raise ValueError("У песни отсутствует идентификатор")

    name = track_data.get("name")
    artist = track_data.get("artist")

    if not name or not artist:
        raise ValueError("У песни отсутствует название или исполнитель")

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT OR IGNORE INTO favorites (
                user_id,
                track_id,
                name,
                artist,
                album,
                duration,
                release_date,
                yandex_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            str(track_id),
            name,
            artist,
            track_data.get("album"),
            track_data.get("duration"),
            track_data.get("release_date"),
            track_data.get("link", track_data.get("yandex_url"))
        ))

        await db.commit()

        return cursor.rowcount > 0


async def get_favorites(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute("""
            SELECT *
            FROM favorites
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,))

        rows = await cursor.fetchall()

        return [dict(row) for row in rows]


async def delete_favorite(user_id: int, favorite_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            DELETE FROM favorites
            WHERE id = ? AND user_id = ?
        """, (favorite_id, user_id))

        await db.commit()

        return cursor.rowcount > 0
