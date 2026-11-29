from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag


@dataclass(frozen=True)
class Track:
    """Metadata and the currently exposed audio source for one track."""

    title: str
    artist: str
    post_url: str
    cover_url: str
    duration: Optional[int]
    post_id: str
    audio_url: str = ""
    album: str = ""
    track_index: Optional[int] = None


def _absolute_url(value: Optional[str], base_url: str = "") -> str:
    if not value:
        return ""
    return urljoin(base_url, value.strip())


def extract_tracks(page: BeautifulSoup, base_url: str = "") -> list[Track]:
    """Extract track metadata from Songsara's li[data-post-id] elements."""
    tracks: list[Track] = []

    for tag in page.select("li[data-post-id]"):
        duration_value = tag.get("data-duration")
        try:
            duration = int(duration_value) if duration_value else None
        except (TypeError, ValueError):
            duration = None

        audio_url = ""
        audio = page.select_one("#ss-player-core-audio")
        if audio:
            audio_url = _absolute_url(
                audio.get("src") or audio.get("data-src"), base_url
            )

        tracks.append(
            Track(
                title=str(tag.get("data-title") or "").strip(),
                artist=str(tag.get("data-artist") or "").strip(),
                post_url=_absolute_url(tag.get("data-post-url"), base_url),
                cover_url=_absolute_url(
                    tag.get("data-cover-url") or tag.get("data-image"), base_url
                ),
                duration=duration,
                post_id=str(tag.get("data-post-id") or "").strip(),
                audio_url=audio_url,
            )
        )

    return tracks


def extract_audio_source(page: BeautifulSoup, base_url: str = "") -> Optional[str]:
    """Read the source exposed by the native HTML audio player."""
    audio = page.select_one("#ss-player-core-audio") or page.find("audio")
    if audio:
        source = audio.get("src") or audio.get("data-src")
        if source:
            return _absolute_url(str(source), base_url)

        nested_source = audio.find("source")
        if isinstance(nested_source, Tag) and nested_source.get("src"):
            return _absolute_url(str(nested_source.get("src")), base_url)

    # Backward compatibility with the previous Songsara markup.
    for tag in page.select("li[data-src]"):
        source = tag.get("data-src")
        if source:
            return _absolute_url(str(source), base_url)

    return None


def extract_download_links(page: BeautifulSoup) -> list[str]:
    """Backward-compatible helper returning exposed audio URLs."""
    source = extract_audio_source(page)
    return [source] if source else []


def extract_album_tracks(page: BeautifulSoup) -> list[Track]:
    """Extract an album playlist from Songsara's rendered album player.

    Preserve data-src exactly as supplied by the page.
    """
    player = page.select_one(
        'div.audioplayer-wrap[data-source-type="album"]'
    )
    if player is None:
        raise ValueError("This Songsara page does not contain an album player.")

    state = str(player.get("data-ss-tracklist-state") or "").strip().lower()
    if state != "ready":
        raise ValueError(
            f"The album tracklist is not ready (state: {state or 'unknown'})."
        )

    playlist = player.select_one("ul.audioplayer-audios")
    if playlist is None:
        raise ValueError("The album player does not contain a track list.")

    tracks: list[Track] = []
    for tag in playlist.select(":scope > li"):
        duration_value = tag.get("data-duration")
        try:
            duration = int(duration_value) if duration_value not in (None, "") else None
        except (TypeError, ValueError):
            duration = None

        index_value = tag.get("data-track-index")
        try:
            track_index = int(index_value) if index_value not in (None, "") else None
        except (TypeError, ValueError):
            track_index = None

        tracks.append(
            Track(
                title=str(tag.get("data-title") or "").strip(),
                artist=str(tag.get("data-artist") or "").strip(),
                post_url="",
                cover_url="",
                duration=duration,
                post_id=str(tag.get("data-post-id") or "").strip(),
                audio_url=str(tag.get("data-src") or "").strip(),
                album=str(tag.get("data-album") or "").strip(),
                track_index=track_index,
            )
        )

    if not tracks:
        raise ValueError("The album tracklist is ready, but it contains no tracks.")
    return tracks
