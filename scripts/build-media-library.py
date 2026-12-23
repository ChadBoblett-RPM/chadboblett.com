#!/usr/bin/env python3
"""Pre-render media.json into the homepage Media and Press section.

Run from the repository root after editing media.json:

    python3 scripts/build-media-library.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA_JSON = ROOT / "media.json"
INDEX_HTML = ROOT / "index.html"
START = "<!-- MEDIA_LIBRARY_START -->"
END = "<!-- MEDIA_LIBRARY_END -->"

LABELS = {
    "article": "Articles",
    "podcast": "Podcasts",
    "video": "Videos",
    "talk": "Talks",
    "post": "Posts",
    "photo": "Photos",
    "mention": "Mentions",
}


def expand_group_name(text: str) -> str:
    return text.replace("RPM Masters", "Rate Per Mile Masters")


def safe_url(url: str) -> str:
    return url if re.match(r"^https?://", url or "", re.I) else "#"


def render_item(item: dict) -> str:
    title = expand_group_name(str(item.get("title") or ""))
    outlet = expand_group_name(str(item.get("outlet") or ""))
    summary = expand_group_name(str(item.get("summary") or ""))
    date = str(item.get("date") or "")
    url = safe_url(str(item.get("url") or ""))
    image = str(item.get("image") or "")
    query = " ".join(part for part in (title, outlet, summary, date) if part).lower()
    thumb = ""
    if image and (safe_url(image) != "#" or not re.match(r"^https?://", image, re.I)):
        thumb = (
            f'<img class="media-thumb" src="{html.escape(image, quote=True)}" '
            f'alt="" loading="lazy" decoding="async">'
        )
    date_html = (
        f' · <time datetime="{html.escape(date, quote=True)}">{html.escape(date)}</time>'
        if date
        else ""
    )
    summary_html = f"<p>{html.escape(summary)}</p>" if summary else ""
    return (
        f'<li class="card" data-q="{html.escape(query, quote=True)}">'
        f'<p class="meta">{html.escape(outlet)}{date_html}</p>'
        f"{thumb}"
        f'<h4><a href="{html.escape(url, quote=True)}">{html.escape(title)}</a></h4>'
        f"{summary_html}</li>"
    )


def render_library(items: list[dict]) -> str:
    groups = []
    for media_type, label in LABELS.items():
        group = [item for item in items if item.get("type") == media_type]
        group.sort(key=lambda item: str(item.get("date") or ""), reverse=True)
        if not group:
            continue
        cards = "".join(render_item(item) for item in group)
        groups.append(
            f'<div class="media-group" data-type="{media_type}">'
            f'<h3>{html.escape(label)} <span class="count">({len(group)})</span></h3>'
            f'<ul class="media-items">{cards}</ul></div>'
        )
    return "\n    ".join(groups)


def main() -> None:
    items = json.loads(MEDIA_JSON.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise SystemExit("media.json must contain a list of items")
    items = [item for item in items if isinstance(item, dict) and item.get("type") in LABELS]
    rendered = render_library(items)
    page = INDEX_HTML.read_text(encoding="utf-8")
    if START not in page or END not in page:
        raise SystemExit("index.html is missing media library markers")
    before, rest = page.split(START, 1)
    _, after = rest.split(END, 1)
    INDEX_HTML.write_text(
        f"{before}{START}\n    {rendered}\n    {END}{after}",
        encoding="utf-8",
    )
    print(f"Rendered {len(items)} media items into {INDEX_HTML.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
