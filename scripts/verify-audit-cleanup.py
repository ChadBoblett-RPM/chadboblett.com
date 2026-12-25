#!/usr/bin/env python3
"""Verify locked content rules for the Dec 23, 2026 audit cleanup."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML_FILES = sorted(ROOT.rglob("*.html"))
PDF = ROOT / "media-kit" / "chad-boblett-media-kit.pdf"


def pdf_text() -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        import subprocess

        subprocess.check_call([sys.executable, "-m", "pip", "install", "pypdf", "-q"])
        from pypdf import PdfReader
    reader = PdfReader(str(PDF))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def count(haystack: str, needle: str, flags: int = 0) -> int:
    return len(re.findall(re.escape(needle), haystack, flags))


def main() -> int:
    html_blob = "\n".join(path.read_text(encoding="utf-8") for path in HTML_FILES)
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    extracted = pdf_text()
    failures = []

    media_page = (ROOT / "media" / "index.html").read_text(encoding="utf-8")
    media_json = (ROOT / "media.json").read_text(encoding="utf-8")
    media_cards = index.count('data-q="')
    media_page_cards = media_page.count('data-q="')
    print(f"index.html media cards: {media_cards}")
    print(f"media/index.html media cards: {media_page_cards}")
    if media_cards != 445:
        failures.append(f"expected 445 rendered media cards, found {media_cards}")
    if media_page_cards != 445:
        failures.append(f"expected 445 rendered media cards on /media/, found {media_page_cards}")
    if "The media library didn't load" in index:
        failures.append("index.html still contains the static media-library failure message")

    headshot_needles = (
        "assets/headshot-440.jpg",
        "assets/headshot-880.jpg",
        "assets/headshot.jpg",
        "/assets/headshot-440.jpg",
        "/assets/headshot-880.jpg",
        "/assets/headshot.jpg",
    )
    for label, blob in (("media.json", media_json), ("index.html media library", index), ("media/index.html", media_page)):
        found = sum(blob.count(needle) for needle in headshot_needles)
        # Portrait headshots remain allowed on homepage hero/about; only flag library/json fallbacks.
        if label != "index.html media library":
            print(f"{label} headshot image refs: {found}")
            if found:
                failures.append(f"{label} still references a headshot image")
        else:
            library = index.split("<!-- MEDIA_LIBRARY_START -->", 1)[-1].split("<!-- MEDIA_LIBRARY_END -->", 1)[0]
            lib_found = sum(library.count(needle) for needle in headshot_needles)
            print(f"homepage media library headshot image refs: {lib_found}")
            if lib_found:
                failures.append("homepage media library still uses a headshot thumbnail")

    thumbs = sorted((ROOT / "assets" / "media").glob("*.jpg"))
    print(f"local YouTube thumbnails: {len(thumbs)}")
    if len(thumbs) != 22:
        failures.append(f"expected 22 local YouTube thumbnails, found {len(thumbs)}")
    for thumb in thumbs:
        if thumb.stat().st_size < 4000:
            failures.append(f"{thumb.relative_to(ROOT)} looks like a placeholder thumbnail")

    checks = {
        "@chadboblett.com": 0,
        "mailto:": 0,
        "36.7K": 0,
        "36,700": 0,
        "36,000": 0,
        "please": 0,
    }
    print("HTML files:", len(HTML_FILES))
    for needle, expected in checks.items():
        flags = re.I if needle == "please" else 0
        found = count(html_blob, needle, flags)
        print(f"HTML {needle!r}: {found}")
        if found != expected:
            failures.append(f"HTML contains {found} occurrence(s) of {needle!r}")

    member_37000 = len(re.findall(r"(?<!\d)37,000(?!\d)", html_blob))
    print(f"HTML standalone '37,000': {member_37000}")
    if member_37000:
        failures.append("HTML contains standalone member-count 37,000")

    allowed_fuel = re.compile(r"fuel card", re.I)
    for rel in ("rpm-masters/index.html", "sponsors/index.html", "media-kit/index.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        stripped = allowed_fuel.sub("", text.replace("tcs-fuel-logo.svg", ""))
        found = count(stripped, "fuel", re.I)
        print(f"{rel} 'fuel' outside approved Triumph fuel-card wording: {found}")
        if found:
            failures.append(f"{rel} still contains fuel outside approved Triumph fuel-card wording")

    print("PDF pages text length:", len(extracted))
    pdf_without_fuel_card = allowed_fuel.sub("", extracted)
    for needle in ("fuel", "@chadboblett.com", "mailto:", "36.7K", "36,700", "36,000", "37,000", "please", "YouTube @ChadBoblett"):
        flags = re.I if needle in {"fuel", "please"} else 0
        haystack = pdf_without_fuel_card if needle == "fuel" else extracted
        found = count(haystack, needle, flags)
        print(f"PDF {needle!r}: {found}")
        if found:
            failures.append(f"PDF contains {found} occurrence(s) of {needle!r}")

    if failures:
        print("FAILURES:")
        for item in failures:
            print("-", item)
        return 1
    print("All locked-rule checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
