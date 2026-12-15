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
