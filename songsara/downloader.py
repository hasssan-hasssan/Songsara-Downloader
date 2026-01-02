import os
import urllib3
import random

from tqdm import tqdm
from colorama import init, Fore
from songsara.utils import current_time, create_filename

init(autoreset=True)


def random_color() -> str:
    colors = [
        Fore.BLUE,
        Fore.CYAN,
        Fore.MAGENTA,
        Fore.LIGHTBLUE_EX,
        Fore.LIGHTCYAN_EX,
        Fore.LIGHTMAGENTA_EX,
    ]
    return random.choice(colors)


def progress_bar_description(track_path: str):
    return f"[{current_time()}] {os.path.basename(track_path)}"


def download_file(dl_link: str, dest: str) -> None:
    color = random_color()
    http = urllib3.PoolManager()
    track_path = create_filename(dl_link, dest)
    try:
        print(f"{color}[{current_time()}] Downloading: {dl_link}")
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
                    desc=f"{color}{progress_bar_description(track_path)}",
                    bar_format="{desc} {bar} | {n_fmt}/{total_fmt} [{rate_fmt}]",
                ) as pbar:
                    with open(track_path, "wb") as out_file:
                        for chunk in response.stream(1024):
                            if chunk:
                                out_file.write(chunk)
                                pbar.update(len(chunk))
                print(
                    f"{Fore.GREEN}[{current_time()}] Success: Downloaded {os.path.basename(track_path)} to {track_path}"
                )
            else:
                print(
                    f"{Fore.RED}[{current_time()}] Failed: {dl_link} (HTTP {response.status})"
                )
        response.release_conn()
    except Exception as e:
        print(f"{Fore.RED}[{current_time()}] Error downloading {dl_link}: {e}")
