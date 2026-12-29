#!/usr/bin/env python3
"""Validate frozen December atlas + working latest master/root data."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "versions" / "2026-12"
LATEST = ROOT
DATA = ROOT / "data"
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
    "election-curation", "community-submissions", "social-good-fund",
}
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
    "fiscalSponsor",
}
FORBIDDEN = {
    "sheetRowId", "rowId", "atlasFit", "fitReason", "imageNote", "Atlas fit", "Fit reason",
}
EXISTING_SGF = {
    "people-s-hub", "the-platform-of-hope", "california-public-banking-alliance",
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


def validate_entry_set(entries, *, expected_count, allow_sgf_source, label):
    require(len(entries) == expected_count, f"{label}: expected {expected_count} entries, found {len(entries)}")
    require(len({e["slug"] for e in entries}) == expected_count, f"{label}: duplicate slug")
    require(all(e.get("schemaVersion") == 2 for e in entries), f"{label}: schemaVersion must be 2")
    require(all(e.get("addedAt") for e in entries), f"{label}: missing addedAt")
    require(all("sheetRowId" not in e for e in entries), f"{label}: sheetRowId must not be published")
    allowed_sources = SOURCES if allow_sgf_source else (SOURCES - {"social-good-fund"})

    for entry in entries:
        name = entry.get("slug", "<missing>")
        unexpected = set(entry) - ALLOWED
        require(not unexpected, f"{label}/{name}: unexpected public fields {unexpected}")
        require(not (FORBIDDEN & set(entry)), f"{label}/{name}: forbidden private fields present")
        require(entry.get("kind") in KINDS, f"{label}/{name}: unknown collection")
        require(set(entry.get("domains") or []) <= DOMAINS, f"{label}/{name}: unknown domain")
        require(set(entry.get("lenses") or []) <= LENSES, f"{label}/{name}: unknown lens")
        require(set(entry.get("sources") or []) <= allowed_sources and bool(entry.get("sources")),
                f"{label}/{name}: invalid sources")
        for field in ("websiteUrl", "imageUrl"):
            public_url(entry.get(field), f"{label}/{name}: {field}")
        for field, limit in (("latitude", 90), ("longitude", 180)):
            value = entry.get(field)
            require(value is None or (isinstance(value, (int, float)) and not isinstance(value, bool)
                                     and -limit <= value <= limit), f"{label}/{name}: invalid {field}")
        require("roles" in entry and "offerings" in entry, f"{label}/{name}: missing roles/offerings")
        require("relationships" in entry, f"{label}/{name}: missing relationships")
        require(entry.get("visibility") == "public", f"{label}/{name}: visibility must be public")
        require("fiscalSponsor" in entry, f"{label}/{name}: fiscalSponsor key required")
        sponsor = entry.get("fiscalSponsor")
        require(sponsor in (None, "Social Good Fund"), f"{label}/{name}: unexpected fiscalSponsor")


def validate_csv(path: Path, entries, expected_count, label):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    require(len(rows) == expected_count, f"{label}: CSV row count")
    require({row["Slug"] for row in rows} == {e["slug"] for e in entries}, f"{label}: CSV/runtime slug mismatch")
    require({row["Name"] for row in rows} == {e["name"] for e in entries}, f"{label}: CSV/runtime name mismatch")
    require("Sheet Row ID" not in path.read_text(), f"{label}: Sheet Row ID column still published")
    require("Fiscal Sponsor" in (rows[0].keys() if rows else []), f"{label}: Fiscal Sponsor column missing")
    require("Atlas fit" not in (rows[0].keys() if rows else []), f"{label}: Atlas fit must stay private")
    require("Fit reason" not in (rows[0].keys() if rows else []), f"{label}: Fit reason must stay private")
    require("Image note" not in (rows[0].keys() if rows else []), f"{label}: Image note must stay private")


def validate_ui(root: Path, label: str, *, expect_sgf: bool):
    css = (root / "styles.css").read_text()
    js = (root / "app.js").read_text()
    html = (root / "index.html").read_text()
    require("accent-color" in css, f"{label}: accent-color missing")
    require("::selection" in css, f"{label}: selection style missing")
    require("invert(1)" in css, f"{label}: dark map tile invert missing")
    require("view-map" in css or "view-map" in js, f"{label}: map overflow class fix missing")
    require("Unassigned / needs review" in html or "__review__" in js, f"{label}: needs-review filter missing")
    require("synonyms.json" in js, f"{label}: synonym search missing")
    require("Atlas directory failed to load" in js, f"{label}: boot error logging missing")
    require("Serve the repository through a local web server" not in js, f"{label}: misleading file:// boot message still present")
    require("continuing without them" in js, f"{label}: synonyms must be optional during boot")
    require("#directory" in html, f"{label}: skip link target missing")
    require("Entries with images are listed first" not in html, f"{label}: hero still explains sort rule")
    require("Election readiness" not in html, f"{label}: stale election band still in HTML")
    require('id="toolbar"' in html, f"{label}: sticky toolbar missing")
    require("home-stack" in html, f"{label}: compact home stack missing")
    require("footer-tools" in html, f"{label}: footer tools row missing")
    require(not BLUE.search(css), f"{label}: blue color found in styles.css")
    require((root / "synonyms.json").is_file(), f"{label}: synonyms.json missing")
    require((root / "favicon.svg").is_file(), f"{label}: favicon missing")
    if expect_sgf:
        require("sgf-only" in html, f"{label}: SGF filter checkbox missing")
        require("Fiscally sponsored by Social Good Fund" in html, f"{label}: SGF filter label missing")
        require("fiscalSponsor" in js, f"{label}: fiscalSponsor handling missing in app.js")
        require("badge sgf" in js or "badge.sgf" in css, f"{label}: SGF badge styles/markup missing")
        require("social-good-fund" in js, f"{label}: social-good-fund source missing")
        require("798" in html or "hero-count" in html, f"{label}: hero count mount missing")
        require("position: sticky" in css and ".top" in css, f"{label}: sticky nav styles missing")
        require(".filters-panel" in css and "position: sticky" in css, f"{label}: sticky filters styles missing")
        require("syncStickyOffsets" in js, f"{label}: sticky offset sync missing")


def main():
    frozen = json.loads((FROZEN / "entries.json").read_text())
    review = json.loads(REVIEW_ENTRIES.read_text())
    latest = json.loads((LATEST / "entries.json").read_text())
    master = json.loads((DATA / "entries.json").read_text())
    shim = json.loads((ROOT / "atlas-2026-12" / "entries.json").read_text())

    # Frozen December release stays at 698 and must not be rewritten by later working edits.
    require(len(frozen) == 698, "frozen versions/2026-12 must remain 698 entries")
    require(len({e["slug"] for e in frozen}) == 698, "frozen duplicate slug")
    review_slugs = {e["slug"] for e in review}
    require(review_slugs <= {e["slug"] for e in frozen}, "review entries missing from frozen December")
    frozen_new = [e for e in frozen if "community-submissions" in e.get("sources", [])]
    require(len(frozen_new) == 28, "frozen expected 28 community submissions")
    require(all("sheetRowId" not in e for e in frozen), "frozen sheetRowId must not be published")
    imaged = [e for e in frozen_new if e.get("image")]
    require(len(imaged) == 27, "frozen expected 27 new images")
    for entry in imaged:
        path = FROZEN / entry["image"]
        require(path.is_file(), "frozen missing image " + entry["image"])
        require(path.stat().st_size > 500, "frozen tiny/broken image " + entry["image"])
    validate_ui(FROZEN, "frozen", expect_sgf=False)

    # Working latest / master: 798 with fiscalSponsor + SGF cohort.
    require(latest == master, "root entries.json must match data/entries.json master")
    require(shim == master, "atlas-2026-12 download shim must match master")
    validate_entry_set(master, expected_count=798, allow_sgf_source=True, label="master")

    sgf = [e for e in master if e.get("fiscalSponsor") == "Social Good Fund"]
    require(len(sgf) == 102, f"expected 102 Social Good Fund sponsored entries, found {len(sgf)}")
    for slug in EXISTING_SGF:
        entry = next(e for e in master if e["slug"] == slug)
        require(entry.get("fiscalSponsor") == "Social Good Fund", slug + " missing fiscalSponsor")

    batch = [e for e in master if e.get("addedAt") == "2026-12-28"]
    require(len(batch) == 100, "expected 100 entries added 2026-12-28")
    require(any(e["slug"] == "kartemquin-films" for e in batch), "Kartemquin Films missing")
    require(sum(1 for e in batch if e.get("fiscalSponsor") == "Social Good Fund") == 99,
            "expected 99 new SGF-sponsored entries")
    require(sum(1 for e in batch if "social-good-fund" in e.get("sources", [])) == 99,
            "expected 99 social-good-fund source entries")
    require(sum(1 for e in batch if "community-submissions" in e.get("sources", [])) == 1,
            "expected Kartemquin community-submissions source")

    for entry in batch:
        require(entry.get("image"), entry["slug"] + ": missing optimized image")
        path = LATEST / entry["image"]
        require(path.is_file(), "missing image " + entry["image"])
        require(path.stat().st_size > 500, "tiny/broken image " + entry["image"])
        require(path.suffix.lower() == ".webp", entry["slug"] + ": image should be webp")

    for entry in master:
        url = entry.get("imageUrl") or ""
        require(not any(part in url for part in GENERIC_IMAGE), entry["slug"] + ": generic social favicon retained")

    econ = next(e for e in master if e["slug"] == "european-community-organizing-network")
    require(econ.get("country") == "", "ECON country should be empty")
    require(econ.get("region") == "Europe", "ECON region should be Europe")

    text = (DATA / "entries.json").read_text() + (DATA / "directory.csv").read_text()
    require(not EMAIL.search(text), "email address in public data")
    require(not any(marker in text.lower() for marker in PRIVATE), "private marker in public data")

    validate_csv(DATA / "directory.csv", master, 798, "master")
    validate_csv(LATEST / "directory.csv", master, 798, "root")
    validate_csv(ROOT / "atlas-2026-12" / "directory.csv", master, 798, "shim")
    validate_ui(LATEST, "latest", expect_sgf=True)

    require("fiscalSponsor" in (ROOT / "ARCHITECTURE.md").read_text(), "ARCHITECTURE.md missing fiscalSponsor")
    require("798" in (ROOT / "CHANGELOG.md").read_text(), "CHANGELOG.md missing 798 working count")
    require("next freeze" in (ROOT / "CHANGELOG.md").read_text().lower()
            or "unreleased" in (ROOT / "CHANGELOG.md").read_text().lower(),
            "CHANGELOG.md should note unreleased/next freeze")

    print("PASS: frozen 698 intact; working latest/master 798 with fiscalSponsor, 102 SGF, 100 new images, no private fields")


if __name__ == "__main__":
    main()
