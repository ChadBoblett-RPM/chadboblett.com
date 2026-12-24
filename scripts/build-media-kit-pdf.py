#!/usr/bin/env python3
"""Rebuild the media kit PDF from the local /media-kit/ page.

Requires Google Chrome or Chromium. Serve the site first, for example:

    python3 -m http.server 8765
    python3 scripts/build-media-kit-pdf.py --url http://127.0.0.1:8765/media-kit/
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "media-kit" / "chad-boblett-media-kit.pdf"


def find_chrome() -> str:
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        path = shutil.which(name)
        if path:
            return path
    raise SystemExit("Google Chrome or Chromium is required to rebuild the media kit PDF")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8765/media-kit/")
    args = parser.parse_args()
    chrome = find_chrome()
    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        "--print-to-pdf-no-header",
        args.url,
    ]
    subprocess.run(cmd, check=True, timeout=90)
    if not PDF_PATH.exists() or PDF_PATH.stat().st_size < 1000:
        raise SystemExit("PDF rebuild failed")
    print(f"Wrote {PDF_PATH.relative_to(ROOT)} ({PDF_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    sys.exit(main())
