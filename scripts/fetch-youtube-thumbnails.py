#!/usr/bin/env python3
"""Download verified YouTube thumbnails for media.json video URLs.

Saves files under assets/media/<slug>.jpg and writes those local paths
back into media.json. Headshot fallbacks are removed from every item.

    python3 scripts/fetch-youtube-thumbnails.py
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA_JSON = ROOT / "media.json"
OUT_DIR = ROOT / "assets" / "media"
HEADSHOT_MARKERS = (
    "headshot-440.jpg",
    "headshot-880.jpg",
    "headshot.jpg",
    "headshot-440.webp",
    "headshot-880.webp",
)
YT_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?(?:[^#]*&)?v=|embed/|shorts/|live/)|youtu\.be/)"
    r"([A-Za-z0-9_-]{11})",
    re.I,
)
QUALITIES = ("maxresdefault", "hqdefault")
MIN_WIDTH = 480
MIN_BYTES = 4000


def youtube_id(url: str) -> str | None:
    match = YT_RE.search(url or "")
    return match.group(1) if match else None


def slugify(title: str, video_id: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")
    slug = slug[:56].strip("-") or "youtube"
    return f"{slug}-{video_id.lower()}"


def jpeg_size(data: bytes) -> tuple[int, int] | None:
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i < len(data) - 8:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height = int.from_bytes(data[i + 5 : i + 7], "big")
            width = int.from_bytes(data[i + 7 : i + 9], "big")
            return width, height
        if marker in (0xD8, 0xD9):
            i += 2
            continue
        seglen = int.from_bytes(data[i + 2 : i + 4], "big")
        i += 2 + seglen
    return None


def is_headshot(path: str) -> bool:
    lowered = (path or "").lower()
    return any(marker in lowered for marker in HEADSHOT_MARKERS)


def fetch(url: str) -> tuple[int, bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "chadboblett.com-media-thumbs/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read(), response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read() if exc.fp else b"", exc.headers.get("Content-Type", "") if exc.headers else ""


def verified_thumbnail(video_id: str) -> tuple[str, bytes, tuple[int, int]]:
    last_error = "no candidate"
    for quality in QUALITIES:
        url = f"https://i.ytimg.com/vi/{video_id}/{quality}.jpg"
        status, data, content_type = fetch(url)
        size = jpeg_size(data) if data else None
        if status != 200:
            last_error = f"{quality} HTTP {status}"
            continue
        if "jpeg" not in content_type.lower() and "jpg" not in content_type.lower() and data[:2] != b"\xff\xd8":
            last_error = f"{quality} not JPEG ({content_type})"
            continue
        if not size or size[0] < MIN_WIDTH or len(data) < MIN_BYTES:
            last_error = f"{quality} placeholder {size} {len(data)}B"
            continue
        return quality, data, size
    raise RuntimeError(f"{video_id}: no verified thumbnail ({last_error})")


def main() -> None:
    items = json.loads(MEDIA_JSON.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise SystemExit("media.json must contain a list of items")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    saved = 0
    removed_headshots = 0
    used_files: set[str] = set()

    for item in items:
        if not isinstance(item, dict):
            continue
        image = str(item.get("image") or "")
        if is_headshot(image):
            item.pop("image", None)
            removed_headshots += 1
            image = ""

        video_id = youtube_id(str(item.get("url") or ""))
        if not video_id:
            if image and is_headshot(image):
                item.pop("image", None)
            continue

        quality, data, size = verified_thumbnail(video_id)
        filename = f"{slugify(str(item.get('title') or ''), video_id)}.jpg"
        dest = OUT_DIR / filename
        dest.write_bytes(data)
        used_files.add(filename)
        item["image"] = f"/assets/media/{filename}"
        saved += 1
        print(f"{video_id} {quality} {size[0]}x{size[1]} -> {item['image']}")

    for leftover in OUT_DIR.glob("*.jpg"):
        if leftover.name not in used_files:
            leftover.unlink()

    MEDIA_JSON.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {saved} YouTube thumbnails")
    print(f"Removed {removed_headshots} headshot fallbacks")


if __name__ == "__main__":
    main()
