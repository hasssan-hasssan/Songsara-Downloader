import os
import random
from urllib.parse import urlparse

import urllib3
from colorama import Fore, init
from tqdm import tqdm

from songsara.utils import current_time, create_filename

init(autoreset=True)


def random_color() -> str:
    return random.choice(
        [
            Fore.BLUE,
            Fore.CYAN,
            Fore.MAGENTA,
            Fore.LIGHTBLUE_EX,
            Fore.LIGHTCYAN_EX,
            Fore.LIGHTMAGENTA_EX,
        ]
    )


def progress_bar_description(track_path: str) -> str:
    return f"[{current_time()}] {os.path.basename(track_path)}"


def download_file(
    dl_link: str,
    dest: str,
    filename: str | None = None,
    referer: str | None = None,
    cookie_header: str | None = None,
    user_agent: str | None = None,
) -> bool:
    """Download to a temporary file and publish it only after completion.

    Signed URLs are used exactly as returned by the page and are never modified.
    A failed or interrupted transfer cannot leave a partial file with the final
    filename; it is safe to retry the download later.
    """
    color = random_color()
    http = urllib3.PoolManager()
    os.makedirs(dest, exist_ok=True)
    track_path = os.path.join(dest, filename) if filename else create_filename(dl_link, dest)
    temporary_path = track_path + ".part"
    headers = {"User-Agent": user_agent or "Mozilla/5.0"}
    if referer:
        headers["Referer"] = referer
    if cookie_header:
        headers["Cookie"] = cookie_header

    try:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)

        print(f"{color}[{current_time()}] Downloading: {urlparse(dl_link).hostname}")
        with http.request(
            "GET",
            dl_link,
            headers=headers,
            preload_content=False,
            redirect=True,
            timeout=urllib3.Timeout(connect=10.0, read=60.0),
        ) as response:
            if response.status != 200:
                print(
                    f"{Fore.RED}[{current_time()}] Download failed: HTTP {response.status}"
                )
                return False

            total_size = int(response.headers.get("Content-Length", 0))
            downloaded_size = 0
            with tqdm(
                total=total_size or None,
                unit="B",
                unit_scale=True,
                unit_divisor=1024,
                desc=f"{color}{progress_bar_description(track_path)}",
                bar_format="{desc} {bar} | {n_fmt}/{total_fmt} [{rate_fmt}]",
            ) as pbar:
                with open(temporary_path, "wb") as output:
                    for chunk in response.stream(64 * 1024):
                        if chunk:
                            output.write(chunk)
                            downloaded_size += len(chunk)
                            pbar.update(len(chunk))

            if total_size and downloaded_size != total_size:
                raise IOError(
                    f"Incomplete download: expected {total_size} bytes, "
                    f"received {downloaded_size} bytes."
                )

        os.replace(temporary_path, track_path)
        print(
            f"{Fore.GREEN}[{current_time()}] Success: saved "
            f"{os.path.basename(track_path)} to {track_path}"
        )
        return True
    except Exception as exc:
        try:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
        except OSError:
            pass
        print(f"{Fore.RED}[{current_time()}] Error downloading audio: {exc}")
        return False
