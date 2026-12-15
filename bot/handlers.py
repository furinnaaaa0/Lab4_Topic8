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


@router.message(Command("favorites"))
async def favorites_handler(message: Message):
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    favorites = await get_favorites(message.from_user.id)

    if not favorites:
        await message.answer(
            "⭐️ Твоё избранное пока пустое.\n\n"
            "Найди песню через /search и добавь её в избранное."
        )
        return

    await message.answer(
        "⭐️ <b>Твоё избранное:</b>",
        parse_mode="HTML"
    )

    for track_data in favorites:
        duration_ms = track_data["duration"] or 0
        minutes = duration_ms // 60000
        seconds = (duration_ms % 60000) // 1000

        text = (
            f"🎵 <b>{track_data['name']}</b>\n"
            f"👤 Исполнитель: {track_data['artist']}\n"
            f"💿 Альбом: {track_data['album'] or 'Неизвестно'}\n"
            f"⏱️ Длительность: {minutes}:{seconds:02d}\n"
        )

        yandex_url = track_data.get("yandex_url")

        # Для старых записей пробуем найти песню в Яндекс Музыке
        if not yandex_url:
            try:
                query = f"{track_data['artist']} {track_data['name']}"
                found_tracks = await search_tracks(query, limit=5)

                for found in found_tracks:
                    same_name = (
                        found["name"].strip().lower()
                        == track_data["name"].strip().lower()
                    )
                    same_artist = (
                        track_data["artist"].strip().lower()
                        in found["artist"].strip().lower()
                    )

                    if same_name and same_artist and found.get("link"):
                        yandex_url = found["link"]
                        break

            except Exception as error:
                print(f"Ошибка поиска старой песни: {error}")

        if yandex_url:
            text += (
                f'\n<a href="{yandex_url}">'
                "🎧 Открыть в Яндекс Музыке</a>"
            )
        else:
            text += "\n🎧 Ссылка на Яндекс Музыку не найдена."

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="❌ Удалить из избранного",
                        callback_data=f"delete:{track_data['id']}"
                    )
                ]
            ]
        )

        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=keyboard
        )


@router.message(Command("settings"))
async def settings_handler(message: Message):
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    user_id = message.from_user.id
    current_limit = await get_settings(user_id)

    await message.answer(
        f"⚙️ <b>Настройки MusicInfoBot</b>\n\n"
        f"Количество результатов поиска: {current_limit}",
        parse_mode="HTML",
        reply_markup=settings_keyboard(current_limit)
    )


@router.message(Command("top"))
async def top_handler(message: Message):
    try:
        await message.answer("🏆 Загружаю глобальный чарт Яндекс Музыки...")

        tracks = await get_yandex_top(10)

        if not tracks:
            await message.answer("Не удалось получить список композиций.")
            return

        text = "🏆 <b>Глобальный ТОП Яндекс Музыки</b>\n\n"

        for track in tracks:
            text += (
                f"{track['mark']} <b>{track['position']}.</b> "
                f"{track['name']}\n"
                f"👤 {track['artist']}\n\n"
            )

        await message.answer(text, parse_mode="HTML")

    except Exception as error:
        await message.answer(
            f"Не удалось загрузить чарт.\nОшибка: {error}"
        )

# Единый обработчик кнопок избранного и настроек
@router.callback_query()
async def callback_handler(callback: CallbackQuery):
    data = callback.data or ""

    if callback.from_user is None:
        await callback.answer("Не удалось определить пользователя.")
        return

    try:
        # Добавление песни в избранное
        if data.startswith("fav:"):
            _, search_id, index_text = data.split(":")
            index = int(index_text)

            cache_key = (
                callback.from_user.id,
                search_id,
                index
            )

            track_data = search_cache.get(cache_key)

            if track_data is None:
                await callback.answer(
                    "Не удалось найти эту песню. Выполни поиск заново.",
                    show_alert=True
                )
                return

            added = await add_favorite(
                callback.from_user.id,
                track_data
            )

            if added:
                await callback.answer(
                    "Песня добавлена в избранное! ⭐️",
                    show_alert=True
                )
            else:
                await callback.answer(
                    "Эта песня уже есть в избранном.",
                    show_alert=True
                )

        # Удаление песни из избранного
        elif data.startswith("delete:"):
            favorite_id = int(data.split(":")[1])

            deleted = await delete_favorite(
                callback.from_user.id,
                favorite_id
            )

            if deleted:
                if isinstance(callback.message, Message):
                    await callback.message.edit_text(
                        "🗑 Песня удалена из избранного."
                    )

                await callback.answer("Песня удалена!")
            else:
                await callback.answer(
                    "Песня не найдена.",
                    show_alert=True
                )

        # Изменение настроек
        elif data.startswith("settings:"):
            limit = int(data.split(":")[1])

            if limit not in (3, 5, 10):
                await callback.answer("Недопустимое значение.")
                return

            await update_settings(callback.from_user.id, limit)

            if isinstance(callback.message, Message):
                await callback.message.edit_text(
                    f"⚙️ <b>Настройки MusicInfoBot</b>\n\n"
                    f"Количество результатов поиска: {limit}",
                    parse_mode="HTML",
                    reply_markup=settings_keyboard(limit)
                )

            await callback.answer("Настройки сохранены!")

        else:
            await callback.answer()

    except Exception as error:
        print(f"Ошибка обработки кнопки: {error}")
        await callback.answer(
            "Не удалось выполнить действие.",
            show_alert=True
        )

