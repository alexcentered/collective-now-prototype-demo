#!/usr/bin/env python3
"""Validate the versioning layout, redirects, and frozen release catalog."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ROOT / "versions"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("FAIL: " + message)


def read(path: Path) -> str:
    require(path.is_file(), f"missing {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def main() -> None:
    catalog = json.loads(read(VERSIONS / "versions.json"))
    latest = catalog.get("latest")
    items = catalog.get("versions") or []
    require(isinstance(latest, str) and latest, "versions.json missing latest")
    require(isinstance(items, list) and items, "versions.json missing versions list")
    ids = [item["id"] for item in items]
    require(latest in ids, "latest id not present in versions list")
    require(len(ids) == len(set(ids)), "duplicate version ids")

    for item in items:
        for key in ("id", "date", "title", "entries", "path", "summary"):
            require(key in item, f"version {item.get('id')} missing {key}")
        require(item.get("frozen") is True, f"{item['id']} must be marked frozen")
        folder = ROOT / item["path"]
        require(folder.is_dir(), f"missing release folder {item['path']}")
        require((folder / "index.html").is_file(), f"{item['path']} missing index.html")
        require((folder / "entries.json").is_file(), f"{item['path']} missing entries.json")
        count = len(json.loads((folder / "entries.json").read_text()))
        require(count == item["entries"], f"{item['id']} entry count mismatch ({count} vs {item['entries']})")
        html = read(folder / "index.html")
        require("version-banner" in html, f"{item['id']} missing frozen-version banner")
        require("See the latest" in html or "latest atlas" in html.lower(), f"{item['id']} banner missing latest link")

    # Latest lives at repo root and matches master data.
    require((ROOT / "index.html").is_file(), "root latest index missing")
    require((ROOT / "entries.json").is_file(), "root entries.json missing")
    require((ROOT / "data" / "entries.json").is_file(), "data/entries.json master missing")
    root_entries = json.loads(read(ROOT / "entries.json"))
    data_entries = json.loads(read(ROOT / "data" / "entries.json"))
    root_count = len(root_entries)
    data_count = len(data_entries)
    require(root_count == data_count, "root entries.json out of sync with data/entries.json")
    require(root_entries == data_entries, "root entries.json bytes/content must match data/entries.json")
    latest_item = next(item for item in items if item["id"] == latest)
    # Root working latest may advance ahead of the newest frozen release until the next freeze.
    require(root_count >= latest_item["entries"],
            "root entry count must be at least the latest frozen catalog count")
    require("fiscalSponsor" in root_entries[0], "working latest missing fiscalSponsor field")
    root_html = read(ROOT / "index.html")
    require("version-banner" not in root_html, "root latest must not show frozen banner")
    require('href="./versions/"' in root_html, "root missing Versions link")
    require("sgf-only" in root_html, "root missing Social Good Fund filter")

    # Compatibility redirects for old public paths.
    redirects = {
        ROOT / "atlas-2026-12" / "index.html": "../versions/2026-12/",
        ROOT / "review-2026-10" / "index.html": "../versions/2026-10/",
    }
    for stub, target in redirects.items():
        html = read(stub)
        require("location.replace" in html, f"{stub.relative_to(ROOT)} missing JS redirect")
        require("http-equiv=\"refresh\"" in html or "http-equiv='refresh'" in html, f"{stub.relative_to(ROOT)} missing meta refresh")
        require('rel="canonical"' in html, f"{stub.relative_to(ROOT)} missing canonical link")
        require(target in html, f"{stub.relative_to(ROOT)} missing target {target}")
        require("location.search" in html and "location.hash" in html, f"{stub.relative_to(ROOT)} must preserve query/hash")
        # Target exists
        dest = (stub.parent / target).resolve()
        require(dest.is_dir() and (dest / "index.html").is_file(), f"redirect target missing for {stub.relative_to(ROOT)} -> {target}")

    # Old download shims remain.
    require((ROOT / "atlas-2026-12" / "entries.json").is_file(), "atlas-2026-12/entries.json shim missing")
    require((ROOT / "atlas-2026-12" / "directory.csv").is_file(), "atlas-2026-12/directory.csv shim missing")
    require((ROOT / "review-2026-10" / "entries.json").is_file(), "review-2026-10/entries.json shim missing")

    # Versions page + release tooling.
    require((VERSIONS / "index.html").is_file(), "versions/index.html missing")
    require("version-list" in read(VERSIONS / "index.html"), "Versions page missing list mount")
    require((ROOT / "scripts" / "release.py").is_file(), "scripts/release.py missing")
    require((ROOT / "RELEASING.md").is_file(), "RELEASING.md missing")
    require((ROOT / "CHANGELOG.md").is_file(), "CHANGELOG.md missing")
    require("never" in read(VERSIONS / "README.md").lower() or "frozen" in read(VERSIONS / "README.md").lower(),
            "versions/README.md should document the freeze rule")

    # No blue chrome in Versions page extras beyond shared styles.
    versions_html = read(VERSIONS / "index.html")
    require(not re.search(r"#38f|#0075ff|dodgerblue|cornflowerblue", versions_html, re.I), "blue found in versions page")

    print(
        f"PASS: {len(items)} frozen versions, latest_frozen={latest} "
        f"({latest_item['entries']}), root/data={root_count}, redirects ok"
    )


if __name__ == "__main__":
    main()
