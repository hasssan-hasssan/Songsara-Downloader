import os
import re
import sys

from colorama import Fore, init

from songsara import __version__
from songsara.auth import login_to_songsara
from songsara.browser import fetch_rendered_page
from songsara.downloader import download_file
from songsara.scraper import extract_audio_source, extract_tracks
from songsara.utils import build_parser, current_time, is_valid_url

init(autoreset=True)


def _safe_filename(title: str, artist: str) -> str:
    stem = " - ".join(part.strip() for part in (artist, title) if part.strip())
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", stem)
    stem = re.sub(r"\\s+", " ", stem).strip(" .")
    return f"{stem or 'songsara-track'}.mp3"


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.version:
        print(f"songsara {__version__}")
        return

    if args.login:
        if args.url and not is_valid_url(args.url):
            parser.error("Please enter a valid Songsara URL.")
        try:
            success = login_to_songsara(args.url)
        except Exception as exc:
            print(f"{Fore.RED}[{current_time()}] Login error: {exc}", file=sys.stderr)
            sys.exit(1)
        if not success:
            sys.exit(2)
        return

    if not args.url:
        parser.error("You didn't pass the URL.")
    if not args.dest:
        parser.error("You didn't pass the destination path.")

    url: str = args.url
    dest: str = args.dest

    if not is_valid_url(url):
        parser.error("Please enter a valid HTTP or HTTPS URL.")

    try:
        print(f"{Fore.YELLOW}[{current_time()}] Opening page in Chromium: {url}")
        page, player_audio_url, cookie_header, user_agent = fetch_rendered_page(url)
        tracks = extract_tracks(page, url)

        if not tracks:
            print(f"{Fore.RED}[{current_time()}] No track metadata found on this page.")
        else:
            for index, track in enumerate(tracks, start=1):
                print(
                    f"{Fore.CYAN}[{index}] {track.artist} - {track.title} "
                    f"(post id: {track.post_id})"
                )

        audio_url = player_audio_url or extract_audio_source(page, url)
        if not audio_url:
            print(
                f"{Fore.RED}[{current_time()}] The player did not expose an audio URL."
            )
            sys.exit(2)

        if not os.path.isdir(dest):
            os.makedirs(dest, exist_ok=True)
            print(f"{Fore.YELLOW}[{current_time()}] Created destination: {dest}")

        filename = (
            _safe_filename(tracks[0].title, tracks[0].artist) if tracks else None
        )
        downloaded = download_file(
            audio_url,
            dest,
            filename=filename,
            referer=url,
            cookie_header=cookie_header,
            user_agent=user_agent,
        )
        if not downloaded:
            sys.exit(1)

        print(f"{Fore.GREEN}[{current_time()}] Task completed.")

    except Exception as exc:
        print(f"{Fore.RED}[{current_time()}] Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
