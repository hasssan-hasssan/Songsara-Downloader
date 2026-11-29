from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode, urlparse

from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

SONGSARA_ORIGIN = "https://songsara.net"
# Keep the profile in the project-local directory used by the manual login test.
# The whole directory is gitignored because it contains authenticated session data.
PROFILE_DIR = Path.cwd() / ".songsara" / "browser-profile"


def _validate_songsara_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in {
        "songsara.net", "www.songsara.net"
    }:
        raise ValueError("Only Songsara URLs are supported.")


def build_login_url(redirect_url: str | None = None) -> str:
    """Build Songsara's login URL with an optional same-site return URL."""
    target = redirect_url or SONGSARA_ORIGIN + "/"
    _validate_songsara_url(target)
    return SONGSARA_ORIGIN + "/login/?" + urlencode({"redirect_to": target})


def login_to_songsara(redirect_url: str | None = None) -> bool:
    """Open a visible, persistent Chromium profile for a user-driven login."""
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    login_url = build_login_url(redirect_url)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR), headless=False
        )
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(login_url, wait_until="domcontentloaded", timeout=30_000)
            print("\nComplete the login in the Chromium window.")
            print("Use either email + password or email + verification code.")
            input("After Songsara redirects you out of the login page, press Enter here... ")

            current = urlparse(page.url)
            if current.netloc.lower() not in {"songsara.net", "www.songsara.net"}:
                print("Login was not confirmed: Chromium is not on Songsara.")
                return False
            if current.path.rstrip("/") == "/login":
                print("Login was not confirmed: the login page is still open.")
                return False

            print(f"Songsara session profile saved at: {PROFILE_DIR}")
            return True
        finally:
            context.close()


def fetch_rendered_page(
    url: str,
    timeout_ms: int = 20_000,
    audio_wait_ms: int = 120_000,
    wait_for_audio: bool | None = None,
) -> tuple[BeautifulSoup, str | None, str | None, str]:
    """Render a track or album page and capture its browser request context.

    Returns the parsed page, the exact player audio URL (or None when
    wait_for_audio is False), a Cookie header, and the browser's User-Agent.
    """
    _validate_songsara_url(url)
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1366, "height": 900},
        )
        try:
            page = context.pages[0] if context.pages else context.new_page()
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            if response is not None and response.status == 403:
                raise RuntimeError(
                    "Songsara returned HTTP 403. Run 'songsara --login' first. "
                    "If you are already signed in, the site may be denying this request."
                )

            if wait_for_audio is None:
                is_album_page = page.locator(
                    'div.audioplayer-wrap[data-source-type="album"]'
                ).count() > 0
                wait_for_audio = not is_album_page

            audio_url = page.evaluate(
                """() => {
                    const audio = document.querySelector(
                        '#ss-player-core-audio'
                    ) || document.querySelector('audio');
                    return audio ? (audio.currentSrc || audio.src || null) : null;
                }"""
            )

            if wait_for_audio and not audio_url:
                print(
                    "\\nNo audio URL is available yet. Click Play in the Chromium "
                    "window; waiting up to two minutes..."
                )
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
                except PlaywrightTimeoutError as exc:
                    raise RuntimeError(
                        "No audio URL appeared. Make sure you are signed in and click "
                        "the track's Play button in the Chromium window."
                    ) from exc

                audio_url = page.evaluate(
                    """() => {
                        const audio = document.querySelector(
                            '#ss-player-core-audio'
                        ) || document.querySelector('audio');
                        return audio ? (audio.currentSrc || audio.src || null) : null;
                    }"""
                )

            if wait_for_audio and not audio_url:
                raise RuntimeError("The player did not expose an audio URL.")

            cookies = context.cookies([audio_url] if audio_url else [url])
            cookie_header = "; ".join(
                f"{cookie['name']}={cookie['value']}" for cookie in cookies
            ) or None
            user_agent = page.evaluate("() => navigator.userAgent")

            return (
                BeautifulSoup(page.content(), "html.parser"),
                audio_url,
                cookie_header,
                user_agent,
            )
        finally:
            context.close()
