import aiosqlite
DB_PATH = "musicbot.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                artist TEXT NOT NULL,
                album TEXT,
                release_date TEXT,
                duration INTEGER,
                link TEXT,
                yandex_url TEXT,
                UNIQUE(user_id, name, artist)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                user_id INTEGER PRIMARY KEY,
                results_limit INTEGER NOT NULL DEFAULT 5
            )
        """)
        await db.commit()


async def add_favorite(user_id: int, track: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT OR IGNORE INTO favorites (
                user_id,
                name,
                artist,
                album,
                release_date,
                duration,
                link,
                yandex_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            track["name"],
            track["artist"],
            track["album"],
            track["release_date"],
            track["duration"],
            track["link"],
            track.get("yandex_url")
        ))

        await db.commit()

        return cursor.rowcount > 0


async def get_favorites(user_id: int):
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

async def get_settings(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT results_limit FROM settings WHERE user_id = ?",
            (user_id,)
        )

        row = await cursor.fetchone()

        if row is None:
            await db.execute(
                "INSERT INTO settings (user_id) VALUES (?)",
                (user_id,)
            )
            await db.commit()
            return 5

        return row[0]


async def update_settings(user_id: int, results_limit: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO settings (user_id, results_limit)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET results_limit = excluded.results_limit
        """, (user_id, results_limit))

        await db.commit()


async def delete_favorite(user_id: int, favorite_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            DELETE FROM favorites
            WHERE id = ? AND user_id = ?
        """, (favorite_id, user_id))

        await db.commit()

        return cursor.rowcount > 0
