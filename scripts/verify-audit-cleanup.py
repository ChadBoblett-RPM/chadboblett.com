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

    media_cards = index.count('class="card" data-q=')
    print(f"index.html media cards: {media_cards}")
    if media_cards != 445:
        failures.append(f"expected 445 rendered media cards, found {media_cards}")
    if "The media library didn't load" in index:
        failures.append("index.html still contains the static media-library failure message")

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
