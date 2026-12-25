#!/usr/bin/env python3
"""Pre-render media.json into the homepage and /media/ library sections.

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
PAGES = (ROOT / "index.html", ROOT / "media" / "index.html")
START = "<!-- MEDIA_LIBRARY_START -->"
END = "<!-- MEDIA_LIBRARY_END -->"
HEADSHOT_MARKERS = (
    "headshot-440.jpg",
    "headshot-880.jpg",
    "headshot.jpg",
    "headshot-440.webp",
    "headshot-880.webp",
)

LABELS = {
    "article": "Articles",
    "podcast": "Podcasts",
    "video": "Videos",
    "talk": "Talks",
    "post": "Posts",
    "photo": "Photos",
    "mention": "Mentions",
}

LINK_LABELS = {
    "article": "Read article",
    "podcast": "Listen",
    "video": "Watch video",
    "talk": "View talk",
    "post": "View post",
    "photo": "View photo",
    "mention": "View mention",
}


def expand_group_name(text: str) -> str:
    return text.replace("RPM Masters", "Rate Per Mile Masters")


def safe_url(url: str) -> str:
    return url if re.match(r"^https?://", url or "", re.I) else "#"


def is_headshot(path: str) -> bool:
    lowered = (path or "").lower()
    return any(marker in lowered for marker in HEADSHOT_MARKERS)


def usable_image(path: str) -> bool:
    if not path or is_headshot(path):
        return False
    if path.startswith("/assets/media/") and path.lower().endswith((".jpg", ".jpeg", ".webp", ".png")):
        return True
    return False


def render_item(item: dict) -> str:
    title = expand_group_name(str(item.get("title") or ""))
    outlet = expand_group_name(str(item.get("outlet") or ""))
    summary = expand_group_name(str(item.get("summary") or ""))
    date = str(item.get("date") or "")
    url = safe_url(str(item.get("url") or ""))
    image = str(item.get("image") or "")
    media_type = str(item.get("type") or "")
    query = " ".join(part for part in (title, outlet, summary, date) if part).lower()
    thumb = ""
    card_class = "card press-card"
    if usable_image(image):
        card_class = "card video-card"
        thumb = (
            f'<img class="media-thumb" src="{html.escape(image, quote=True)}" '
            f'alt="" width="1280" height="720" loading="lazy" decoding="async">'
        )
    date_html = (
        f' · <time datetime="{html.escape(date, quote=True)}">{html.escape(date)}</time>'
        if date
        else ""
    )
    summary_html = f"<p>{html.escape(summary)}</p>" if summary else ""
    link_label = LINK_LABELS.get(media_type, "Open")
    return (
        f'<li class="{card_class}" data-q="{html.escape(query, quote=True)}">'
        f"{thumb}"
        f'<p class="meta">{html.escape(outlet)}{date_html}</p>'
        f'<h4><a href="{html.escape(url, quote=True)}">{html.escape(title)}</a></h4>'
        f"{summary_html}"
        f'<p class="media-link"><a href="{html.escape(url, quote=True)}">{html.escape(link_label)}</a></p>'
        f"</li>"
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


def write_page(path: Path, rendered: str) -> None:
    page = path.read_text(encoding="utf-8")
    if START not in page or END not in page:
        raise SystemExit(f"{path.relative_to(ROOT)} is missing media library markers")
    before, rest = page.split(START, 1)
    _, after = rest.split(END, 1)
    path.write_text(
        f"{before}{START}\n    {rendered}\n    {END}{after}",
        encoding="utf-8",
    )


def main() -> None:
    items = json.loads(MEDIA_JSON.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise SystemExit("media.json must contain a list of items")
    items = [item for item in items if isinstance(item, dict) and item.get("type") in LABELS]
    rendered = render_library(items)
    for page in PAGES:
        write_page(page, rendered)
        print(f"Rendered {len(items)} media items into {page.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
