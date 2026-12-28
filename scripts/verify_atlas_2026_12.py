#!/usr/bin/env python3
"""Validate the atlas-2026-12 public snapshot."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "atlas-2026-12"
EMAIL = re.compile(r"[\w.\-+]+@[\w.\-]+\.[A-Za-z]{2,}")
PRIVATE = ("docs.google.com", "drive.google.com", "our connection", "point person", "submitter")


def require(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)


def main():
    entries = json.loads((ATLAS / "entries.json").read_text())
    review = json.loads((ROOT / "review-2026-10" / "entries.json").read_text())
    require(len(entries) == 698, "expected 698 entries")
    require(len({e["slug"] for e in entries}) == 698, "duplicate slug")
    review_slugs = {e["slug"] for e in review}
    require(review_slugs <= {e["slug"] for e in entries}, "review entries missing")
    new = [e for e in entries if "community-submissions" in e.get("sources", [])]
    carried = [e for e in entries if e["slug"] in review_slugs]
    require(len(new) == 28, "expected 28 new entries")
    require(all(e.get("addedAt") for e in entries), "missing addedAt")
    require(max(e["addedAt"] for e in carried) < min(e["addedAt"] for e in new), "new entries are not the newest")
    imaged = [e for e in new if e.get("image")]
    require(len(imaged) == 26, "expected 26 new images")
    for entry in imaged:
        require((ATLAS / entry["image"]).is_file(), "missing image " + entry["image"])
    text = (ATLAS / "entries.json").read_text() + (ATLAS / "directory.csv").read_text()
    require(not EMAIL.search(text), "email address in public data")
    require(not any(marker in text.lower() for marker in PRIVATE), "private marker in public data")
    with (ATLAS / "directory.csv").open(newline="") as handle:
        rows = list(csv.reader(handle))
    require(len(rows) == 699, "CSV row count")
    require("Community submissions (Dec 2026)" in (ATLAS / "directory.csv").read_text(), "generic source label missing")
    print("PASS: 698 atlas entries, 28 new, 26 new images, public fields only")


if __name__ == "__main__":
    main()
