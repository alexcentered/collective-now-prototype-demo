#!/usr/bin/env python3
"""Snapshot the current latest atlas into versions/<id>/ and update the catalog.

Usage:
  python3 scripts/release.py 2027-01 --date 2027-01-15 --title "January atlas" \\
    --summary "One-line public summary of what changed."

The latest app lives at the repository root and reads public data from data/.
Frozen dated releases under versions/ must not be edited after publish.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
VERSIONS = ROOT / "versions"
ID_RE = re.compile(r"^[0-9]{4}-[0-9]{2}(?:-[0-9]{2})?$")

LATEST_FILES = [
    "index.html", "app.js", "styles.css", "favicon.svg", "entries.json",
    "directory.csv", "synonyms.json", "ARCHITECTURE.md",
]
LATEST_DIRS = ["fonts", "media", "vendor"]

BANNER = """<div class="version-banner" role="status">
  <span>You're viewing a frozen dated release.</span>
  <a href="../../">See the latest atlas</a>
  <a href="../">All versions</a>
</div>
"""

BANNER_CSS = """
.version-banner {
  display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center;
  padding: 10px 14px; border-bottom: 1px solid var(--line, #2e2e2e);
  background: var(--bg-2, #111); color: var(--muted, #a8a8a8); font-size: 0.92rem;
}
.version-banner a { color: var(--fg, #f5f5f5); }
"""


def die(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def sync_latest_from_data() -> None:
    """Copy master public data into the root latest app."""
    for name in ("entries.json", "directory.csv", "synonyms.json"):
        src = DATA / name
        if not src.is_file():
            die(f"missing master data file data/{name}")
        shutil.copy2(src, ROOT / name)


def count_entries(path: Path) -> int:
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        die(f"{path} is not a JSON array")
    return len(data)


def inject_frozen_chrome(index_path: Path) -> None:
    html = index_path.read_text()
    if "version-banner" not in html:
        html = html.replace("<body>", "<body>\n" + BANNER, 1)
        html = html.replace("</head>", f"<style>{BANNER_CSS}</style>\n</head>", 1)
    # Point version-relative nav/footer links at the archive.
    html = html.replace('href="./versions/"', 'href="../"')
    html = html.replace('href="./versions/2026-10/"', 'href="../2026-10/"')
    html = html.replace('href="./versions/2026-10-15/"', 'href="../2026-10-15/"')
    if 'href="../">Versions</a>' not in html and "Architecture</a>" in html:
        html = html.replace(
            '<a href="#/architecture">Architecture</a>',
            '<a href="#/architecture">Architecture</a>\n        <a href="../">Versions</a>',
        )
    index_path.write_text(html)


def snapshot(version_id: str) -> Path:
    dest = VERSIONS / version_id
    if dest.exists():
        die(f"versions/{version_id}/ already exists — frozen releases are never overwritten")
    dest.mkdir(parents=True)
    for name in LATEST_FILES:
        src = ROOT / name
        if src.is_file():
            shutil.copy2(src, dest / name)
    for name in LATEST_DIRS:
        src = ROOT / name
        if src.is_dir():
            shutil.copytree(src, dest / name, dirs_exist_ok=True)
    inject_frozen_chrome(dest / "index.html")
    return dest


def update_catalog(version_id: str, date: str, title: str, summary: str, entries: int) -> None:
    catalog_path = VERSIONS / "versions.json"
    catalog = json.loads(catalog_path.read_text())
    item = {
        "id": version_id,
        "date": date,
        "title": title,
        "entries": entries,
        "path": f"versions/{version_id}/",
        "summary": summary,
        "frozen": True,
    }
    catalog["latest"] = version_id
    catalog["versions"] = [item] + [v for v in catalog.get("versions", []) if v.get("id") != version_id]
    catalog_path.write_text(json.dumps(catalog, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version_id", help="Dated id such as 2027-01 or 2027-01-15")
    parser.add_argument("--date", required=True, help="ISO date for the Versions page, e.g. 2027-01-15")
    parser.add_argument("--title", required=True, help="Short public title")
    parser.add_argument("--summary", required=True, help="One-line public summary of changes")
    parser.add_argument("--skip-data-sync", action="store_true", help="Do not copy data/ into root before snapshotting")
    args = parser.parse_args()

    if not ID_RE.match(args.version_id):
        die("version id must look like YYYY-MM or YYYY-MM-DD")

    if not args.skip_data_sync:
        sync_latest_from_data()

    entries = count_entries(ROOT / "entries.json")
    dest = snapshot(args.version_id)
    update_catalog(args.version_id, args.date, args.title, args.summary, entries)

    print(f"Wrote frozen release {dest.relative_to(ROOT)} ({entries} entries)")
    print("Updated versions/versions.json")
    print()
    print("Next git commands (do not run until the release PR is approved):")
    print(f'  git add versions/{args.version_id} versions/versions.json data entries.json directory.csv synonyms.json')
    print(f'  git commit -m "Release atlas {args.version_id}"')
    print(f'  git tag -a version-{args.version_id} -m "Collective Now atlas {args.version_id} ({entries} entries)"')
    print("  git push origin main --follow-tags")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
