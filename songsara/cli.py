import sys
import os

from songsara import __version__
from songsara.utils import (
    build_parser,
    is_valid_url,
    check_connection,
    fetch_webpage,
    current_time,
)
from songsara.downloader import download_file
from songsara.scraper import extract_download_links

from colorama import init, Fore

init(autoreset=True)


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.url and not args.dest:
        parser.print_help()
        sys.exit(0)

    if args.version:
        print(f"songsara {__version__}")
        sys.exit(0)

    if not args.url:
        parser.error(f"{Fore.RED}You didn't pass the url")

    if not args.dest:
        parser.error(f"{Fore.RED}You didn't pass destination path")

    url: str = args.url
    dest: str = args.dest

    try:
        if not is_valid_url(url):
            print(
                f"{Fore.RED}[{current_time}] Invalid URL. Please enter a valid HTTP or HTTPS address."
            )
            sys.exit(0)

        if not check_connection(url):
            print(f"{Fore.RED}[{current_time()}] Connection error. Unable to reach the server.")
            sys.exit(0)
        else:
            print(f"{Fore.GREEN}[{current_time()}] Connection stablished.")

        page = fetch_webpage(url)
        download_links = extract_download_links(page)

        if not os.path.exists(dest):
            os.makedirs(dest)
            print(
                f"{Fore.YELLOW}[{current_time()}] Directory not found. It has been created successfully."
            )

        for dl_link in download_links:
            download_file(dl_link, dest)

        print(f"{Fore.GREEN}[{current_time()}] Task Completed.")

    except Exception as e:
        print(f"{Fore.RED}\n[X] Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
