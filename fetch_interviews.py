import json
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

ARCHIVE = "https://git.github.io/rev_news/archive/"
OUTPUT = Path("data/raw/interviews.json")


def get_soup(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    response.encoding = "utf-8"
    return BeautifulSoup(response.text, "html.parser")


def fetch_interviews():
    interviews = []
    seen = set()
    for link in get_soup(ARCHIVE).find_all("a", href=True):
        if not re.search(r"edition-\d+/?$", link["href"]):
            continue
        url = urljoin(ARCHIVE, link["href"])
        if url in seen:
            continue
        seen.add(url)

        title = link.get_text(strip=True)
        for heading_tag in get_soup(url).find_all("h2"):
            heading = heading_tag.get_text(" ", strip=True)
            if "Developer Spotlight" not in heading:
                continue

            details = []
            for tag in heading_tag.find_next_siblings():
                if tag.name == "h2":
                    break
                details.append(tag.get_text(" ", strip=True))

            interviews.append({
                "name": heading.split(":", 1)[-1].strip(" ¶#"),
                "edition": title,
                "url": url,
                "details": "\n".join(details),
            })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(interviews, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(interviews)} interviews -> {OUTPUT}")
    return interviews


if __name__ == "__main__":
    fetch_interviews()
