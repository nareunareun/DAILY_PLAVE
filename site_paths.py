"""Resolve the independent Pages working tree from this code checkout."""
from pathlib import Path
import os

SITE = Path(__file__).resolve().parent / "site"


def use_site():
    if not (SITE / "archive" / "dates.js").is_file():
        raise SystemExit("Missing gh-pages working tree in site/. See README.md.")
    if not (SITE / ".git").exists():
        raise SystemExit("Use a separate gh-pages checkout for site/.")
    os.chdir(SITE)
