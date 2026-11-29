import argparse
import requests
import os

from datetime import datetime
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from colorama import init, Fore

init(autoreset=True)
req = requests.Session()


def current_time() -> str:
    return datetime.now().strftime("%m/%d/%Y, %H:%M:%S")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="songsara",
        description="Songsara Downloader - Simple and Fast",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("--url", help="The URL of the Songsara track or playlist page.")
    parser.add_argument("--dest", help="The destination path: path/to/store/files")
    parser.add_argument(
        "--login",
        action="store_true",
        help="Open Chromium to sign in to Songsara and save the session locally.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Display current installed version",
    )
    return parser


def is_valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def check_connection(url: str) -> bool:
    print(f"{Fore.YELLOW}[{current_time()}] Check connection: {url}")
    status_code = str(req.get(url).status_code)
    return status_code.startswith("2")


def fetch_webpage(url: str) -> BeautifulSoup:
    print(f"{Fore.YELLOW}[{current_time()}] Fetch webpage: {url}")
    html = req.get(url).content
    return BeautifulSoup(html, "html.parser")


def create_filename(url: str, dest: str) -> str:
    filename = os.path.basename(url).replace(" ", "_").lower()
    return os.path.join(dest, filename)
