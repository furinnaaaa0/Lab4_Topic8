import asyncio

from yandex_music import Client


client = None


def _get_client():
    global client

    if client is None:
        client = Client().init()

    return client


def _search_tracks(query: str, limit: int = 5):
    music_client = _get_client()

    result = music_client.search(query, type_="track")

    if not result.tracks or not result.tracks.results:
        return []

    tracks = []

    for track in result.tracks.results[:limit]:
        artists = ", ".join(
            artist.name for artist in (track.artists or [])
        )

        albums = getattr(track, "albums", None) or []
        album = albums[0] if albums else None

        album_id = getattr(album, "id", None) if album else None
        track_id = getattr(track, "id", None)

        link = ""

        if album_id and track_id:
            link = (
                f"https://music.yandex.ru/album/"
                f"{album_id}/track/{track_id}"
            )

        cover = getattr(track, "cover_uri", None)

        if cover:
            cover = "https://" + cover.replace("%%", "200x200")
        else:
            cover = ""

        tracks.append({
            "name": getattr(track, "title", "Неизвестно"),
            "artist": artists or "Неизвестный исполнитель",
            "album": getattr(album, "title", "Неизвестно")
            if album else "Неизвестно",
            "release_date": getattr(album, "release_date", "")
            if album else "",
            "duration": getattr(track, "duration_ms", 0) or 0,
            "cover": cover,
            "link": link
        })

    return tracks


async def search_tracks(query: str, limit: int = 5):
    try:
        return await asyncio.to_thread(
            _search_tracks, query, limit
        )
    except Exception as error:
        raise RuntimeError(
            f"Ошибка поиска в Яндекс Музыке: {error}"
        ) from error


def _get_yandex_top(limit: int = 10):
    music_client = _get_client()

    chart_info = music_client.chart("world")

    if chart_info is None or chart_info.chart is None:
        raise RuntimeError("Яндекс Музыка не вернула чарт.")

    tracks = []

    for item in chart_info.chart.tracks[:limit]:
        track = item.track
        chart = item.chart

        if track is None or chart is None:
            continue

        artists = ", ".join(
            artist.name for artist in (track.artists or [])
        )

        if chart.progress == "down":
            mark = "🔻"
        elif chart.progress == "up":
            mark = "🔺"
        elif chart.progress == "new":
            mark = "🆕"
        else:
            mark = "👑" if chart.position == 1 else "🎵"

        tracks.append({
            "position": chart.position,
            "name": track.title,
            "artist": artists or "Неизвестный исполнитель",
            "mark": mark
        })

    return tracks


async def get_yandex_top(limit: int = 10):
    try:
        return await asyncio.to_thread(
            _get_yandex_top, limit
        )
    except Exception as error:
        raise RuntimeError(
            f"Не удалось получить глобальный чарт Яндекс Музыки: {error}"
        ) from error