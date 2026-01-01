from bs4 import BeautifulSoup


def extract_download_links(page: BeautifulSoup) -> list[str]:
    return [
        tag.get("data-src") for tag in page.find_all("li") if tag.get("data-src", None)
    ]
