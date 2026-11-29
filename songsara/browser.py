from __future__ import annotations

from urllib.parse import urlparse

from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


def fetch_rendered_page(
    url: str,
    timeout_ms: int = 20_000,
    audio_wait_ms: int = 12_000,
) -> tuple[BeautifulSoup, str | None]:
    """Render a page and return its parsed HTML plus the audio URL exposed by its player.

    This waits for the site's normal player initialization. It does not attempt to
    manufacture or alter signed media URLs.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("A valid HTTP or HTTPS URL is required.")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)

            try:
                page.wait_for_function(
                    """() => {
                        const audio = document.querySelector(
                            '#ss-player-core-audio'
                        ) || document.querySelector('audio');
                        return Boolean(audio && (audio.currentSrc || audio.src));
                    }""",
                    timeout=audio_wait_ms,
                )
            except PlaywrightTimeoutError:
                # Some pages expose the player only after a user starts playback.
                # Return the rendered markup so callers can report that clearly.
                pass

            audio_url = page.evaluate(
                """() => {
                    const audio = document.querySelector(
                        '#ss-player-core-audio'
                    ) || document.querySelector('audio');
                    return audio ? (audio.currentSrc || audio.src || null) : null;
                }"""
            )
            html = page.content()
            return BeautifulSoup(html, "html.parser"), audio_url
        finally:
            browser.close()
