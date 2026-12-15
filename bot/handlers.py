import uuid

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from services.yandex_api import search_tracks, get_yandex_top
from database.db import (
    add_favorite,
    get_favorites,
    get_settings,
    update_settings,
    delete_favorite
)


router = Router()

# Временное хранилище результатов поиска
search_cache = {}


def settings_keyboard(current_limit: int):
    buttons = []

    for limit in (3, 5, 10):
        buttons.append(
            InlineKeyboardButton(
                text=f"{'✅ ' if limit == current_limit else ''}{limit} песен",
                callback_data=f"settings:{limit}"
            )
        )

    return InlineKeyboardMarkup(inline_keyboard=[buttons])


@router.message(Command("start"))
async def start_handler(message: Message):
    await message.answer(
        "Привет! Я MusicInfoBot — музыкальный справочник.\n\n"
        "Я помогу находить информацию о песнях, исполнителях "
        "и музыкальных альбомах.\n\n"
        "Используй /help, чтобы посмотреть доступные команды."
    )


@router.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(
        "Доступные команды:\n\n"
        "/start — запуск бота\n"
        "/help — список команд\n"
        "/search — поиск песни\n"
        "/favorites — избранное\n"
        "/settings — настройки\n"
        "/top — топ Яндекс Музыки\n"
    )


@router.message(Command("search"))
async def search_handler(message: Message):
    message_text = message.text or ""
    query = message_text.replace("/search", "", 1).strip()

    if not query:
        await message.answer(
            "Напиши название песни или исполнителя.\n\n"
            "Например: /search Imagine Dragons"
        )
        return

    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    user_id = message.from_user.id

    await message.answer("Ищу песни в Яндекс Музыке, пожалуйста, подожди...")

    try:
        limit = await get_settings(user_id)

        tracks = await search_tracks(query, limit=limit)

        query_lower = query.lower()

        tracks.sort(
            key=lambda track: (
                query_lower not in track["name"].lower(),
                query_lower not in track["artist"].lower()
            )
        )

        if not tracks:
            await message.answer("По твоему запросу ничего не найдено.")
            return

        search_id = uuid.uuid4().hex[:8]

        for index, track_data in enumerate(tracks):
            duration_ms = track_data["duration"] or 0
            minutes = duration_ms // 60000
            seconds = (duration_ms % 60000) // 1000

            release_date = track_data["release_date"] or "Неизвестно"

            # Ссылка уже получена из Яндекс Музыки
            track_data["yandex_url"] = track_data["link"]

            text = (
                f"🎵 <b>{track_data['name']}</b>\n"
                f"👤 Исполнитель: {track_data['artist']}\n"
                f"💿 Альбом: {track_data['album']}\n"
                f"📅 Дата выпуска: {release_date[:10]}\n"
                f"⏱️ Длительность: {minutes}:{seconds:02d}\n"
            )

            if track_data["yandex_url"]:
                text += (
                    f'\n<a href="{track_data["yandex_url"]}">'
                    "🎧 Открыть в Яндекс Музыке</a>"
                )
            else:
                text += "\n🎧 Ссылка на композицию недоступна."

            cache_key = (user_id, search_id, index)
            search_cache[cache_key] = track_data

            keyboard = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="⭐️ Добавить в избранное",
                            callback_data=f"fav:{search_id}:{index}"
                        )
                    ]
                ]
            )

            await message.answer(
                text,
                parse_mode="HTML",
                reply_markup=keyboard
            )

    except Exception as error:
        print(f"Ошибка поиска: {error}")
        await message.answer(
            "Не удалось выполнить поиск. Попробуй ещё раз позже."
        )
