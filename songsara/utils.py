import argparse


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
