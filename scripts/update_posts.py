"""Replace the posts block in index.html with the latest posts from the Substack RSS feed."""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED_URL = "https://mesrop.substack.com/feed"
POST_COUNT = 3
INDEX = Path(__file__).resolve().parent.parent / "index.html"
BLOCK = re.compile(r"(<!-- substack:start -->).*?\n([ \t]*<!-- substack:end -->)", re.S)


def fetch_feed_xml(url: str) -> bytes:
    # Substack answers 403 to non-browser User-Agents, from GitHub Actions runners too.
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8",
    }
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def format_item_as_row(item: ET.Element) -> str:
    title = html.escape(item.findtext("title", "").strip())
    link = html.escape(item.findtext("link", "").strip(), quote=True)
    description = html.escape(item.findtext("description", "").strip())
    date = parsedate_to_datetime(item.findtext("pubDate", "")).strftime("%b %d, %Y")
    return (
        f'      <li class="row"><div class="when">{date}</div><div><h3>'
        f'<a class="talk-link" href="{link}" target="_blank" rel="noopener">{title}</a>'
        f"</h3><p>{description}</p></div></li>"
    )


def main() -> int:
    items = ET.fromstring(fetch_feed_xml(FEED_URL)).findall("./channel/item")[:POST_COUNT]
    if not items:
        print("Feed has no posts; index.html left unchanged", file=sys.stderr)
        return 1
    page = INDEX.read_text(encoding="utf-8", newline="")
    newline = "\r\n" if "\r\n" in page else "\n"
    rows = newline.join(format_item_as_row(item) for item in items)
    updated, found = BLOCK.subn(lambda m: m.group(1) + newline + rows + newline + m.group(2), page)
    if not found:
        print("Markers <!-- substack:start/end --> not found; index.html left unchanged", file=sys.stderr)
        return 1
    INDEX.write_text(updated, encoding="utf-8", newline="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
