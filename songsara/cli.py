import sys
import os

from songsara import __version__
from songsara.utils import (
    build_parser,
    is_valid_url,
    check_connection,
    fetch_webpage,
    current_time,
    download_file,
)
from songsara.scraper import extract_download_links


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
        parser.error("You didn't pass the url")

    if not args.dest:
        parser.error("You didn't pass destination path")

    url: str = args.url
    dest: str = args.dest

    try:
        if not is_valid_url(url):
            print(
                f"[{current_time}] Invalid URL. Please enter a valid HTTP or HTTPS address."
            )
            sys.exit(0)

        if not check_connection(url):
            print(f"[{current_time()}] Connection error. Unable to reach the server.")
            sys.exit(0)
        else:
            print(f"[{current_time()}] Connection stablished.")

        page = fetch_webpage(url)
        download_links = extract_download_links(page)

        if not os.path.exists(dest):
            os.makedirs(dest)
            print(
                f"[{current_time()}] Directory not found. It has been created successfully."
            )

        for dl_link in download_links:
            download_file(dl_link, dest)

        print(f"[{current_time()}] Task Completed.")

    except Exception as e:
        print(f"\n[X] Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
