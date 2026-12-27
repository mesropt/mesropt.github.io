"""Replace the posts block in index.html with the latest posts from the Substack RSS feed."""
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

FEED_URL = "https://mesrop.substack.com/feed"
# Substack answers 403 to GitHub Actions runners, so the feed is read through rss2json.com.
FEED_AS_JSON_URL = "https://api.rss2json.com/v1/api.json?rss_url=" + urllib.parse.quote(FEED_URL, safe="")
POST_COUNT = 3
INDEX = Path(__file__).resolve().parent.parent / "index.html"
BLOCK = re.compile(r"(<!-- substack:start -->).*?\n([ \t]*<!-- substack:end -->)", re.S)


def fetch_feed_items(url: str) -> list[dict]:
    request = urllib.request.Request(url, headers={"User-Agent": "mesropt.github.io posts updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        feed = json.load(response)
    if feed.get("status") != "ok":
        raise RuntimeError(f"rss2json could not read the feed: {feed.get('message')}")
    return feed["items"]


def format_item_as_row(item: dict) -> str:
    title = html.escape(item["title"].strip())
    link = html.escape(item["link"].strip(), quote=True)
    description = html.escape(item["description"].strip())
    date = datetime.strptime(item["pubDate"], "%Y-%m-%d %H:%M:%S").strftime("%b %d, %Y")
    return (
        f'      <li class="row"><div class="when">{date}</div><div><h3>'
        f'<a class="talk-link" href="{link}" target="_blank" rel="noopener">{title}</a>'
        f"</h3><p>{description}</p></div></li>"
    )


def main() -> int:
    items = fetch_feed_items(FEED_AS_JSON_URL)[:POST_COUNT]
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
