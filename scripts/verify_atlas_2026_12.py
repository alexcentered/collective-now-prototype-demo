#!/usr/bin/env python3
"""Validate the atlas-2026-12 public snapshot and static UI contracts."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
# December atlas now lives as the frozen dated release; root mirrors it as "latest".
ATLAS = ROOT / "versions" / "2026-12"
LATEST = ROOT
REVIEW_ENTRIES = ROOT / "versions" / "2026-10" / "entries.json"
EMAIL = re.compile(r"[\w.\-+]+@[\w.\-]+\.[A-Za-z]{2,}")
PRIVATE = (
    "docs.google.com", "drive.google.com", "our connection", "point person",
    "submitter", "whatsapp", "signal.group", "ss_email_id",
)
GENERIC_IMAGE = (
    "instagram.com/favicon", "facebook.com/favicon", "ssl.gstatic.com/docs",
)
KINDS = {"artist", "community", "event", "map", "media", "organization", "resource"}
LENSES = {"Environmental", "Political", "Social", "Economic", "Well-being"}
DOMAINS = {
    "Arts, Culture & Media", "Community & Place", "Economy, Ownership & Labor",
    "Education & Learning", "Environment, Energy & Ecology",
    "Facilitation, Process & Dialogue", "Food & Agriculture",
    "Governance, Democracy & Decision-Making", "Health, Care & Healing",
    "Justice, Safety & Accountability", "Land & Housing",
    "Movement-Building & Organizing", "Technology & Digital Infrastructure",
}
SOURCES = {
    "existing-directory", "master-spreadsheet", "airtable-directory",
    "election-curation", "community-submissions",
}
# Known browser/Leaflet blue chrome values that must not appear in atlas styles.
BLUE = re.compile(
    r"#38f\b|#0075ff\b|#4[Cc]7[Bb][Ee]1\b|"
    r"rgb\(\s*0\s*,\s*117\s*,\s*255\s*\)|"
    r"rgba?\(\s*51\s*,\s*181\s*,\s*229|"
    r"rgb\(\s*153\s*,\s*200\s*,\s*255\s*\)|"
    r"dodgerblue|cornflowerblue",
    re.I,
)
ALLOWED = {
    "slug", "name", "kind", "summary", "websiteUrl", "city", "state", "region",
    "country", "neighborhood", "topics", "imageUrl", "imageKind", "image",
    "latitude", "longitude", "domains", "lenses", "categoryStatus", "sources",
    "publisher", "note", "verified", "election", "summaryAttribution", "endsAt",
    "startsAt", "addedAt", "updatedAt", "sourceLabel", "entityType", "roles",
    "offerings", "visibility", "locationPrecision", "schemaVersion", "postalCode",
    "serviceArea", "coverageZips", "emergencyCapabilities", "disasterCategories",
    "locationCode", "alertScope", "status", "hubType", "relationships",
}


def require(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)


def public_url(value, label):
    if not value:
        return
    parsed = urlparse(value)
    require(parsed.scheme in {"http", "https"} and parsed.hostname, label + ": invalid public URL")
    require(not parsed.username and not parsed.password, label + ": URL contains credentials")


def main():
    entries = json.loads((ATLAS / "entries.json").read_text())
    review = json.loads(REVIEW_ENTRIES.read_text())
    latest_entries = json.loads((LATEST / "entries.json").read_text())
    require(latest_entries == entries, "root latest entries.json must match versions/2026-12")
    require((ROOT / "data" / "entries.json").read_text() == (ATLAS / "entries.json").read_text(),
            "data/entries.json master must match the December atlas")
    require(len(entries) == 698, "expected 698 entries")
    require(len({e["slug"] for e in entries}) == 698, "duplicate slug")
    review_slugs = {e["slug"] for e in review}
    require(review_slugs <= {e["slug"] for e in entries}, "review entries missing")
    new = [e for e in entries if "community-submissions" in e.get("sources", [])]
    carried = [e for e in entries if e["slug"] in review_slugs]
    require(len(new) == 28, "expected 28 new entries")
    require(all(e.get("addedAt") for e in entries), "missing addedAt")
    require(all(e.get("schemaVersion") == 2 for e in entries), "schemaVersion must be 2")
    require(max(e["addedAt"] for e in carried) < min(e["addedAt"] for e in new), "new entries are not the newest")
    require(all("sheetRowId" not in e for e in entries), "sheetRowId must not be published")

    for entry in entries:
        name = entry.get("slug", "<missing>")
        require(set(entry) <= ALLOWED, name + ": unexpected public fields " + str(set(entry) - ALLOWED))
        require(entry.get("kind") in KINDS, name + ": unknown collection")
        require(set(entry.get("domains") or []) <= DOMAINS, name + ": unknown domain")
        require(set(entry.get("lenses") or []) <= LENSES, name + ": unknown lens")
        require(set(entry.get("sources") or []) <= SOURCES and bool(entry.get("sources")), name + ": invalid sources")
        for field in ("websiteUrl", "imageUrl"):
            public_url(entry.get(field), name + ": " + field)
        for field, limit in (("latitude", 90), ("longitude", 180)):
            value = entry.get(field)
            require(value is None or (isinstance(value, (int, float)) and not isinstance(value, bool)
                                     and -limit <= value <= limit), name + ": invalid " + field)
        require("roles" in entry and "offerings" in entry, name + ": missing roles/offerings")
        require("relationships" in entry, name + ": missing relationships")
        require(entry.get("visibility") == "public", name + ": visibility must be public")

    imaged = [e for e in new if e.get("image")]
    require(len(imaged) == 27, "expected 27 new images")
    require(any(e["slug"] == "no-ice-philly" and e.get("image") for e in new), "NO ICE Philly image missing")
    require(any(e["slug"] == "columbus-in-mutual-aid" and not e.get("image") for e in new), "Columbus should remain without image")
    for entry in imaged:
        path = ATLAS / entry["image"]
        require(path.is_file(), "missing image " + entry["image"])
        require(path.stat().st_size > 500, "tiny/broken image " + entry["image"])

    for entry in entries:
        url = entry.get("imageUrl") or ""
        require(not any(part in url for part in GENERIC_IMAGE), entry["slug"] + ": generic social favicon retained")

    econ = next(e for e in entries if e["slug"] == "european-community-organizing-network")
    require(econ.get("country") == "", "ECON country should be empty")
    require(econ.get("region") == "Europe", "ECON region should be Europe")

    text = (ATLAS / "entries.json").read_text() + (ATLAS / "directory.csv").read_text()
    require(not EMAIL.search(text), "email address in public data")
    require(not any(marker in text.lower() for marker in PRIVATE), "private marker in public data")
    require("Sheet Row ID" not in (ATLAS / "directory.csv").read_text(), "Sheet Row ID column still published")

    with (ATLAS / "directory.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    require(len(rows) == 698, "CSV row count")
    require({row["Slug"] for row in rows} == {e["slug"] for e in entries}, "CSV/runtime slug mismatch")
    require({row["Name"] for row in rows} == {e["name"] for e in entries}, "CSV/runtime name mismatch")

    css = (ATLAS / "styles.css").read_text()
    js = (ATLAS / "app.js").read_text()
    html = (ATLAS / "index.html").read_text()
    require("accent-color" in css, "accent-color missing")
    require("::selection" in css, "selection style missing")
    require("invert(1)" in css, "dark map tile invert missing")
    require("view-map" in css or "view-map" in js, "map overflow class fix missing")
    require("Unassigned / needs review" in html or "__review__" in js, "needs-review filter missing")
    require("synonyms.json" in js, "synonym search missing")
    require("Atlas directory failed to load" in js, "boot error logging missing")
    require("Serve the repository through a local web server" not in js, "misleading file:// boot message still present")
    require("continuing without them" in js, "synonyms must be optional during boot")
    require("#directory" in html, "skip link target missing")
    require("Entries with images are listed first" not in html, "hero still explains sort rule")
    require("Election readiness" not in html, "stale election band still in HTML")
    require('id="toolbar"' in html, "sticky toolbar missing")
    require("home-stack" in html, "compact home stack missing")
    require("footer-tools" in html, "footer tools row missing")
    # No intentional blue chrome in atlas styles
    require(not BLUE.search(css), "blue color found in styles.css")
    require((ATLAS / "synonyms.json").is_file(), "synonyms.json missing")
    require((ATLAS / "favicon.svg").is_file(), "favicon missing")

    print("PASS: 698 atlas entries, 28 new, 27 new images, schema v2, no private fields, monochrome checks")


if __name__ == "__main__":
    main()
