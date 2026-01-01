import argparse
import requests
import os
import urllib3

from datetime import datetime
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from tqdm import tqdm

req = requests.Session()


def current_time() -> str:
    return datetime.now().strftime("%m/%d/%Y, %H:%M:%S")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="songsara",
        description="Songsara Downloader - Simple and Fast",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "--url",
        help="The URL of the page that contains the playlist.",
    )

    parser.add_argument(
        "--dest",
        help="The destination path: path/to/store/files",
    )

    parser.add_argument(
        "--version",
        help="Display current installed version",
    )

    return parser


def is_valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def check_connection(url: str) -> bool:
    print(f"[{current_time()}] Check connection: {url}")
    status_code = str(req.get(url).status_code)
    return status_code.startswith("2")


def fetch_webpage(url: str) -> BeautifulSoup:
    print(f"[{current_time()}] Fetch webpage: {url}")
    html = req.get(url).content
    soup = BeautifulSoup(html, "html.parser")
    return soup


def create_filename(url: str, dest: str) -> str:
    filename = os.path.basename(url).replace(" ", "_").lower()
    return os.path.join(dest, filename)


def progress_bar_description(track_path: str):
    return f"[{current_time()}] {os.path.basename(track_path)}"


def download_file(dl_link: str, dest: str) -> None:
    http = urllib3.PoolManager()
    track_path = create_filename(dl_link, dest)
    try:
        print(f"[{current_time()}] Downloading: {dl_link}")
        head_response = http.request("HEAD", dl_link)
        total_size_bytes = int(head_response.headers.get("Content-Length", 0))
        total_size_gb = total_size_bytes / (1024**3)
        head_response.release_conn()

        with http.request("GET", dl_link, preload_content=False) as response:
            if response.status == 200:
                with tqdm(
                    total=total_size_bytes,
                    unit="B",
                    unit_scale=True,
                    unit_divisor=1024,
                    desc=progress_bar_description(track_path),
                    bar_format="{desc} {bar} | {n_fmt}/{total_fmt} [{rate_fmt}]",
                ) as pbar:
                    with open(track_path, "wb") as out_file:
                        for chunk in response.stream(1024):
                            if chunk:
                                out_file.write(chunk)
                                pbar.update(len(chunk))
                print(
                    f"[{current_time()}] Success: Downloaded {os.path.basename(track_path)} to {track_path}"
                )
            else:
                print(f"[{current_time()}] Failed: {dl_link} (HTTP {response.status})")
        response.release_conn()
    except Exception as e:
        print(f"[{current_time()}] Error downloading {dl_link}: {e}")
