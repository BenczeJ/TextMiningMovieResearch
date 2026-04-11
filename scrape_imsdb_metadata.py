# Created with Github Copilot in VSCode
# @ 2026.04.11 14:19
# Model: Auto
# Prompt: "build a scraper that goes through the script links in https://imsdb.com/all-scripts.html and extracts some metadata about the movies including Genres, Script Date and Movie Release Date. The downloaded data should be stored in a csv format with each row being identified by the movie name (the part of the url between /Movie Scripts/ and Script.html). If you are able to visit websites do that to understand the html structure, if not than use code to fetch the html and understand the structure. For reference "17 Again" has all three of the required metadata. "
# ----------------------------------------------------------------------------------------------------------------
import argparse
import csv
import re
import time
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urljoin, urlparse, unquote

import requests
from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

BASE_URL = "https://imsdb.com"
ALL_SCRIPTS_URL = urljoin(BASE_URL, "/all-scripts.html")
SCRIPT_LINK_PATTERN = re.compile(r"/Movie(?:%20|\s)Scripts/.+?Script\.html$", re.IGNORECASE)
@dataclass
class MovieMetadata:
    movie_name: str
    movie_name_url_part: str
    script_page_url: str
    genres: str
    script_date: str
    movie_release_date: str



def get_html(session: requests.Session, url: str, timeout: int = 30) -> str:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text



def extract_script_links(all_scripts_html: str) -> list[str]:
    soup = BeautifulSoup(all_scripts_html, "html.parser")
    links: list[str] = []
    seen: set[str] = set()

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        absolute = urljoin(BASE_URL, href)
        parsed = urlparse(absolute)

        if not SCRIPT_LINK_PATTERN.search(parsed.path):
            continue

        canonical = requests.utils.requote_uri(urljoin(BASE_URL, parsed.path))
        if canonical in seen:
            continue

        seen.add(canonical)
        links.append(canonical)

    return links



def extract_movie_name(script_page_url: str) -> tuple[str, str]:
    parsed_path = urlparse(script_page_url).path
    decoded_path = unquote(parsed_path)
    prefix = "/Movie Scripts/"
    suffix = " Script.html"

    if decoded_path.startswith(prefix) and decoded_path.endswith(suffix):
        name = decoded_path[len(prefix) : -len(suffix)]
        return name, name

    # Fallback in case the URL shape changes slightly.
    name_guess = decoded_path.rsplit("/", 1)[-1].replace("Script.html", "").strip()
    return name_guess, name_guess



def extract_labeled_value(soup: BeautifulSoup, label: str) -> str:
    tag = soup.find("b", string=re.compile(rf"^\s*{re.escape(label)}\s*$", re.IGNORECASE))
    if not tag:
        return ""

    parts: list[str] = []
    for sibling in tag.next_siblings:
        if isinstance(sibling, Tag) and sibling.name == "br":
            break

        if isinstance(sibling, NavigableString):
            parts.append(str(sibling))
        elif isinstance(sibling, Tag):
            parts.append(sibling.get_text(" ", strip=True))

    value = re.sub(r"\s+", " ", " ".join(parts)).strip()
    return value.lstrip(": ").strip()



def parse_movie_metadata(script_page_url: str, html: str) -> MovieMetadata:
    soup = BeautifulSoup(html, "html.parser")

    movie_name, movie_name_url_part = extract_movie_name(script_page_url)
    script_date = extract_labeled_value(soup, "Script Date")
    movie_release_date = extract_labeled_value(soup, "Movie Release Date")

    genres: list[str] = []
    genres_label = soup.find("b", string=re.compile(r"^\s*Genres\s*$", re.IGNORECASE))
    if genres_label and genres_label.parent:
        genre_tags = genres_label.parent.find_all("a", href=re.compile(r"^/genre/", re.IGNORECASE))
        genres = sorted({tag.get_text(strip=True) for tag in genre_tags if tag.get_text(strip=True)})

    return MovieMetadata(
        movie_name=movie_name,
        movie_name_url_part=movie_name_url_part,
        script_page_url=script_page_url,
        genres="|".join(genres),
        script_date=script_date,
        movie_release_date=movie_release_date,
    )



def scrape_metadata(script_links: Iterable[str], delay: float = 0.2) -> list[MovieMetadata]:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (compatible; IMSDbMetadataScraper/1.0; +https://imsdb.com)"
        }
    )

    records: list[MovieMetadata] = []
    total = len(script_links) if isinstance(script_links, list) else None

    for index, link in enumerate(script_links, start=1):
        try:
            html = get_html(session, link)
            record = parse_movie_metadata(link, html)
            records.append(record)
        except requests.RequestException as exc:
            print(f"[{index}/{total or '?'}] request failed: {link} ({exc})")
        except Exception as exc:
            print(f"[{index}/{total or '?'}] parse failed: {link} ({exc})")

        if delay > 0:
            time.sleep(delay)

        if total and (index % 25 == 0 or index == total):
            print(f"Progress: {index}/{total}", flush=True)

    return records



def write_csv(records: list[MovieMetadata], output_path: str) -> None:
    with open(output_path, "w", encoding="utf-8", newline="") as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=[
                "movie_name",
                "movie_name_url_part",
                "script_page_url",
                "genres",
                "script_date",
                "movie_release_date",
            ],
        )
        writer.writeheader()
        for record in records:
            writer.writerow(record.__dict__)



def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape IMSDb movie metadata (genres, script date, release date)."
    )
    parser.add_argument(
        "--output",
        default="imsdb_movie_metadata.csv",
        help="Output CSV path. Default: imsdb_movie_metadata.csv",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Optional max number of script pages to scrape for testing.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Delay in seconds between requests. Default: 0.2",
    )
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (compatible; IMSDbMetadataScraper/1.0; +https://imsdb.com)"
        }
    )

    print(f"Fetching script index: {ALL_SCRIPTS_URL}")
    all_scripts_html = get_html(session, ALL_SCRIPTS_URL)
    script_links = extract_script_links(all_scripts_html)

    if args.limit and args.limit > 0:
        script_links = script_links[: args.limit]

    print(f"Found {len(script_links)} script links to process")
    records = scrape_metadata(script_links, delay=args.delay)
    write_csv(records, args.output)
    print(f"Saved {len(records)} rows to {args.output}")


if __name__ == "__main__":
    main()
