import sys
from songsara import __version__
from songsara.utils import build_parser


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


if __name__ == "__main__":
    main()
