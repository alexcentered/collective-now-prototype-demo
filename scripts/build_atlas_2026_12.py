#!/usr/bin/env python3
"""Build the atlas-2026-12 public snapshot from review-2026-10 plus the December submissions.

The submissions CSV is read from a path passed as a CLI argument (or a local default).
Only public fields are written. Internal spreadsheet row IDs are never published.
"""
import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "review-2026-10" / "entries.json"
OUT = ROOT / "atlas-2026-12"
DEFAULT_CSV = Path("/tmp/atlas-new-entries-public.csv")

# City-level coordinates, matching the precision already used in the review snapshot.
PLACES = {
    ("Philadelphia", "PA"): (39.95258, -75.16522, "Northeast"),
    ("Blacksburg", "VA"): (37.22957, -80.41394, "South"),
    ("Chicago", "IL"): (41.87556, -87.62442, "Midwest"),
    ("Columbus", "IN"): (39.20144, -85.92138, "Midwest"),
    ("Indianapolis", "IN"): (39.76833, -86.15835, "Midwest"),
    ("Atlanta", "GA"): (33.74899, -84.38798, "South"),
    ("Oak Park", "IL"): (41.88503, -87.78450, "Midwest"),
    ("Kennett Square", "PA"): (39.84678, -75.71160, "Northeast"),
    ("Washington", "DC"): (38.90719, -77.03687, "South"),
    ("Toronto", ""): (43.65323, -79.38318, ""),
    ("New York", "NY"): (40.71278, -74.00594, "Northeast"),
    ("Seattle", "WA"): (47.60621, -122.33207, "West"),
    ("Los Angeles", "CA"): (34.05223, -118.24368, "West"),
}

# Public descriptions drawn from each entry's own public page. No contact details.
NEW = {
    "671": {
        "slug": "ice-287g-tracker",
        "summary": "A public map of 287(g) agreements between ICE and state or local law enforcement, published so communities can see where those contracts are in force.",
        "image": "media/new/ice-287g-tracker.webp",
        "imageKind": "image",
    },
    "672": {
        "slug": "no-ice-philly",
        "summary": "A Philadelphia volunteer group organizing public actions and community response against ICE. Its listed public page is the group's Instagram account.",
        "image": "media/new/no-ice-philly.webp",
        "imageKind": "image",
        "note": "Public banner image from the group Linktree page.",
    },
    "673": {
        "slug": "the-point-is-to-change-the-world",
        "summary": "Selected writings of Andaiye, edited by Alissa Trotz and published by Pluto Press. The collection gathers essays, letters, and journal entries on gender, race, class, and power in Caribbean political struggle.",
        "image": "media/new/the-point-is-to-change-the-world.webp",
        "imageKind": "image",
        "publisher": "Pluto Press",
    },
    "674": {
        "slug": "center-for-food-systems-and-community-transformation",
        "summary": "A Virginia Tech outreach and extension center working at the nexus of food, agriculture, and society to explore and catalyze a food system where all may thrive.",
        "image": "media/new/center-for-food-systems-and-community-transformation.webp",
        "imageKind": "image",
    },
    "675": {
        "slug": "respair-production-and-media",
        "summary": "A Chicago movement-journalism and media organization producing podcasts, films, and media projects with communities that are challenging power and reimagining public life.",
        "image": "media/new/respair-production-and-media.webp",
        "imageKind": "logo",
    },
    "676": {
        "slug": "european-community-organizing-network",
        "summary": "A hub for the community organizing movement in Europe, linking about 25 civil society organizations and groups in 14 countries.",
        "image": "media/new/european-community-organizing-network.webp",
        "imageKind": "logo",
        "country": "",
        "region": "Europe",
    },
    "680": {
        "slug": "columbus-in-mutual-aid",
        "summary": "A mutual aid group based in Columbus, Indiana. The listed public page is a Facebook profile, which did not load as a public page during this review.",
        "image": None,
        "imageKind": "",
        "note": "No public image could be confirmed because the listed Facebook page was not publicly readable.",
    },
    "681": {
        "slug": "third-space-indy",
        "summary": "An Indianapolis podcast about local community, connecting listeners with neighbors, organizers, creatives, and neighborhood leaders.",
        "image": "media/new/third-space-indy.webp",
        "imageKind": "logo",
    },
    "682": {
        "slug": "art-coop-solidarity-economy-arts-directory",
        "summary": "A directory of solidarity-economy arts and culture efforts across the United States, published by Art.coop.",
        "image": "media/new/art-coop-solidarity-economy-arts-directory.webp",
        "imageKind": "logo",
    },
    "683": {
        "slug": "atlanta-dsa",
        "summary": "The Atlanta chapter of Democratic Socialists of America, organizing for a society run democratically by working people.",
        "image": "media/new/atlanta-dsa.webp",
        "imageKind": "logo",
    },
    "684": {
        "slug": "chicagos-asset-atlas",
        "summary": "A map of Peace Fellows organizations and neighborhood assets across Chicago, published with the Goldin Institute.",
        "image": "media/new/chicagos-asset-atlas.webp",
        "imageKind": "logo",
    },
    "685": {
        "slug": "kinfolk-colab",
        "summary": "A community center in Oak Park that centers Black voices and culture and offers free, community-funded space for gatherings and programs.",
        "image": "media/new/kinfolk-colab.webp",
        "imageKind": "logo",
    },
    "686": {
        "slug": "kennett-community-grocer",
        "summary": "A community-owned grocery store in Kennett Square, Pennsylvania, offering locally sourced food. Member-owners have a voice in how the store is run.",
        "image": "media/new/kennett-community-grocer.webp",
        "imageKind": "logo",
    },
    "687": {
        "slug": "the-turning-tide",
        "summary": "A global online convergence hosted by Next System on December 4, 2026, for organizers, researchers, and allies to share struggles and strengthen solidarity for system change.",
        "image": "media/new/the-turning-tide.webp",
        "imageKind": "image",
        "startsAt": "2026-12-04T17:00:00Z",
        "endsAt": "2026-12-04T20:00:00Z",
        "publisher": "Next System",
    },
    "688": {
        "slug": "new-america",
        "summary": "A think tank developing ideas and policy solutions on democracy, education and work, technology, and family well-being.",
        "image": "media/new/new-america.webp",
        "imageKind": "logo",
    },
    "689": {
        "slug": "community-purchasing-alliance",
        "summary": "A purchasing cooperative that helps member institutions lower building operating costs, including energy, facilities, and related services, and reinvest savings in their missions.",
        "image": "media/new/community-purchasing-alliance.webp",
        "imageKind": "logo",
    },
    "690": {
        "slug": "energy-democracy-project",
        "summary": "A collaboration of local, frontline organizations working to democratize energy and support the health of communities and ecosystems.",
        "image": "media/new/energy-democracy-project.webp",
        "imageKind": "logo",
    },
    "691": {
        "slug": "reclaim-philadelphia",
        "summary": "A member-led political organization in Philadelphia with neighborhood chapters, working for a government accountable to residents.",
        "image": "media/new/reclaim-philadelphia.webp",
        "imageKind": "logo",
    },
    "692": {
        "slug": "department-of-neighbouring",
        "summary": "A Toronto civic research and policy practice focused on neighbouring: the relationships, care, and coordination that let people and institutions act together.",
        "image": "media/new/department-of-neighbouring.webp",
        "imageKind": "logo",
    },
    "693": {
        "slug": "black-geographies-pre-conference",
        "summary": "The Black Geographies Specialty Group pre-conference on February 7, 2027, at Hunter College in New York, ahead of the AAG Annual Meeting. The gathering is free and includes workshops, roundtables, and community dialogue.",
        "image": "media/new/black-geographies-pre-conference.webp",
        "imageKind": "logo",
        "startsAt": "2027-02-07T00:00:00-05:00",
        "endsAt": "2027-02-08T00:00:00-05:00",
        "publisher": "Black Geographies Specialty Group",
    },
    "694": {
        "slug": "peoples-economy-lab",
        "summary": "A Seattle organization advancing a just transition to a solidarity economy in Washington, including community and worker ownership.",
        "image": "media/new/peoples-economy-lab.webp",
        "imageKind": "logo",
    },
    "695": {
        "slug": "islands-of-coherence",
        "summary": "A Work That Reconnects Network initiative to start and nourish local, place-based communities of support around the world.",
        "image": "media/new/islands-of-coherence.webp",
        "imageKind": "image",
        "publisher": "Work That Reconnects Network",
    },
    "696": {
        "slug": "convergence-magazine",
        "summary": "A magazine for organizers and activists, publishing articles, videos, and podcasts on movement strategy and grassroots practice.",
        "image": "media/new/convergence-magazine.webp",
        "imageKind": "logo",
    },
    "697": {
        "slug": "better-future",
        "summary": "A newsletter and podcast from Better Future Media, hosted by Michael Mezz, covering people, projects, and ideas working toward a more just and regenerative future.",
        "image": "media/new/better-future.webp",
        "imageKind": "logo",
    },
    "698": {
        "slug": "michael-mezz",
        "summary": "A Los Angeles storyteller working at the intersection of economics, climate, and culture, and founder of Better Future Media.",
        "image": "media/new/michael-mezz.webp",
        "imageKind": "image",
    },
    "699": {
        "slug": "pattie-gonia",
        "summary": "A drag queen, environmentalist, and advocate for inclusivity in the outdoors, and co-founder of the Outdoorist Oath.",
        "image": "media/new/pattie-gonia.webp",
        "imageKind": "image",
    },
    "700": {
        "slug": "lampejo-popular-school",
        "summary": "A Coding Rights popular school offering free workshops on technopolitics, communication, and digital care in cities across Brazil.",
        "image": "media/new/lampejo-popular-school.webp",
        "imageKind": "image",
        "publisher": "Coding Rights",
    },
    "701": {
        "slug": "coding-rights",
        "summary": "A Brazilian feminist organization working on human rights in the development, use, and regulation of technology, including research, advocacy, and digital-care training.",
        "image": "media/new/coding-rights.webp",
        "imageKind": "image",
    },
}


def split_list(value):
    return [part.strip() for part in re.split(r"[;]", value or "") if part.strip()]


ORG_ARTIST_NAMES = {
    "Art.Coop", "Englewood Arts Collective", "Just Seeds Artist Cooperative",
}


def entity_type(kind, name):
    if name in ORG_ARTIST_NAMES:
        return "organization"
    if kind == "artist" or name in {"Michael Mezz (Michael Mezzatesta)", "Pattie Gonia"}:
        return "person"
    if kind == "event":
        return "event"
    if kind == "community":
        return "community"
    if kind == "media":
        return "media"
    if kind in {"resource", "map"}:
        return "resource"
    return "organization"


def roles_for(kind, name, topics, domains):
    et = entity_type(kind, name)
    roles = []
    if et == "person":
        roles.append("person")
        if any("coach" in t.casefold() or "healing" in t.casefold() for t in topics + domains):
            roles.extend(["wellness coach", "healing"])
        if any("story" in t.casefold() or "media" in t.casefold() for t in topics + domains):
            roles.append("storyteller")
    elif et == "media":
        roles.append("publisher")
    elif et == "event":
        roles.append("gathering")
    elif et == "community":
        roles.append("community")
    elif et == "resource":
        roles.append("resource")
    else:
        roles.append("organization")
        if kind == "artist":
            roles.append("artist cooperative")
    seen = set()
    out = []
    for role in roles:
        key = role.casefold()
        if key not in seen:
            seen.add(key)
            out.append(role)
    return out


def offerings_for(topics, domains):
    seen = set()
    out = []
    for item in list(topics or []) + list(domains or []):
        key = item.casefold()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def schema_fields(entry):
    """Attach forward-compatible public schema fields without inventing private data."""
    text = " ".join([
        entry.get("name") or "", entry.get("summary") or "",
        " ".join(entry.get("topics") or []), " ".join(entry.get("domains") or []),
    ]).casefold()
    hubs = {
        "library": "library", "bookstore": "bookstore", "farm": "farm",
        "pantry": "pantry", "clinic": "clinic", "community center": "community center",
        "mutual aid": "mutual aid hub",
    }
    hub = None
    for needle, label in hubs.items():
        if needle in text:
            hub = label
            break
    emergency = []
    for tag in ("shelter", "clinic", "warming", "generator", "mutual aid", "rapid response", "disaster"):
        if tag in text:
            emergency.append(tag)
    return {
        "schemaVersion": 2,
        "updatedAt": entry.get("updatedAt") or entry.get("addedAt"),
        "postalCode": entry.get("postalCode"),
        "serviceArea": entry.get("serviceArea") or [],
        "coverageZips": entry.get("coverageZips") or [],
        "emergencyCapabilities": entry.get("emergencyCapabilities") or emergency,
        "disasterCategories": entry.get("disasterCategories") or list(emergency),
        "locationCode": entry.get("locationCode"),
        "alertScope": entry.get("alertScope"),
        "status": entry.get("status") or ("past" if entry.get("endsAt") else "listed"),
        "hubType": entry.get("hubType") or hub,
        "relationships": entry.get("relationships") or [],
    }


def write_directory_csv(entries):
    field_map = [
        ("Slug", "slug"), ("Name", "name"), ("Collection", "kind"), ("Summary", "summary"),
        ("Website URL", "websiteUrl"), ("City", "city"), ("State", "state"), ("Region", "region"),
        ("Country", "country"), ("Neighborhood", "neighborhood"), ("Topics", "topics"),
        ("Image URL", "imageUrl"), ("Image Kind", "imageKind"), ("Image", "image"),
        ("Latitude", "latitude"), ("Longitude", "longitude"), ("Domains", "domains"),
        ("Lenses", "lenses"), ("Category Status", "categoryStatus"), ("Sources", "sources"),
        ("Publisher", "publisher"), ("Note", "note"), ("Verified", "verified"),
        ("Election", "election"), ("Summary Attribution", "summaryAttribution"),
        ("Starts At", "startsAt"), ("Ends At", "endsAt"), ("Added At", "addedAt"),
        ("Updated At", "updatedAt"), ("Source Label", "sourceLabel"), ("Entity Type", "entityType"),
        ("Roles", "roles"), ("Offerings", "offerings"), ("Visibility", "visibility"),
        ("Location Precision", "locationPrecision"), ("Schema Version", "schemaVersion"),
        ("Postal Code", "postalCode"), ("Service Area", "serviceArea"), ("Coverage Zips", "coverageZips"),
        ("Emergency Capabilities", "emergencyCapabilities"), ("Disaster Categories", "disasterCategories"),
        ("Location Code", "locationCode"), ("Alert Scope", "alertScope"), ("Status", "status"),
        ("Hub Type", "hubType"), ("Relationships", "relationships"),
    ]
    with (OUT / "directory.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[col for col, _ in field_map])
        writer.writeheader()
        for entry in entries:
            row = {}
            for col, key in field_map:
                value = entry.get(key)
                if isinstance(value, list):
                    if key == "relationships":
                        value = json.dumps(value, ensure_ascii=False)
                    else:
                        value = "; ".join(str(item) for item in value)
                elif value is None:
                    value = ""
                elif isinstance(value, bool):
                    value = "true" if value else "false"
                else:
                    value = str(value)
                row[col] = value
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description="Build atlas-2026-12 public snapshot")
    parser.add_argument(
        "csv_path",
        nargs="?",
        default=str(DEFAULT_CSV),
        help="Path to the December submissions CSV (outside the public repo)",
    )
    args = parser.parse_args()
    csv_in = Path(args.csv_path)
    if not csv_in.is_file():
        raise SystemExit(f"submissions CSV not found: {csv_in}")

    review = json.loads(REVIEW.read_text())
    original_slugs = {entry["slug"] for entry in json.loads((ROOT / "entries.json").read_text())}
    manifest = json.loads((ROOT / "assets" / "manifest.json").read_text())
    entries = []
    for entry in review:
        item = dict(entry)
        item.pop("sheetRowId", None)
        item["addedAt"] = "2026-10-15" if entry["slug"] in original_slugs else "2026-10-31"
        item["entityType"] = entity_type(entry["kind"], entry["name"])
        item["roles"] = roles_for(entry["kind"], entry["name"], entry.get("topics") or [], entry.get("domains") or [])
        item["offerings"] = offerings_for(entry.get("topics") or [], entry.get("domains") or [])
        item["visibility"] = "public"
        item["locationPrecision"] = "city" if entry.get("latitude") is not None else "unknown"
        local = manifest.get(entry["slug"])
        item["image"] = ("media/art/" + Path(local).name) if local else item.get("image")
        item.update(schema_fields(item))
        entries.append(item)

    with csv_in.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 28:
        raise SystemExit(f"expected 28 submissions, found {len(rows)}")

    existing_slugs = {entry["slug"] for entry in entries}
    for row in rows:
        spec = NEW[row["Sheet Row ID"]]
        if spec["slug"] in existing_slugs:
            raise SystemExit("duplicate slug " + spec["slug"])
        city = row["City"].strip()
        state = row["State"].strip()
        country = spec["country"] if "country" in spec else row["Country"].strip()
        lat = lon = None
        region = spec.get("region") or ""
        precision = "unknown"
        if (city, state) in PLACES:
            lat, lon, place_region = PLACES[(city, state)]
            region = region or place_region
            precision = "city"
        elif (city, "") in PLACES:
            lat, lon, place_region = PLACES[(city, "")]
            region = region or place_region
            precision = "city"
        topics = split_list(row["Original tags"])
        domains = split_list(row["AI Suggested — Detailed Taxonomy (13)"])
        lenses = split_list(row["AI Suggested — Broad Taxonomy (5)"])
        item = {
            "slug": spec["slug"],
            "kind": row["Collection"].strip(),
            "name": row["Name"].strip(),
            "summary": spec["summary"],
            "websiteUrl": row["Website"].strip() or None,
            "city": city,
            "state": state,
            "region": region,
            "country": country,
            "neighborhood": "",
            "topics": topics,
            "imageUrl": None,
            "imageKind": spec["imageKind"],
            "image": spec["image"],
            "latitude": lat,
            "longitude": lon,
            "domains": domains,
            "lenses": lenses,
            "categoryStatus": row["Category review status"].strip(),
            "sources": ["community-submissions"],
            "sourceLabel": row["Sources"].strip(),
            "addedAt": row["Added date"].strip(),
            "entityType": entity_type(row["Collection"].strip(), row["Name"].strip()),
            "roles": roles_for(row["Collection"].strip(), row["Name"].strip(), topics, domains),
            "offerings": offerings_for(topics, domains),
            "visibility": "public",
            "locationPrecision": precision,
            "summaryAttribution": "Written from the entry's public page",
        }
        if spec.get("publisher"):
            item["publisher"] = spec["publisher"]
        if spec.get("note"):
            item["note"] = spec["note"]
        if spec.get("startsAt"):
            item["startsAt"] = spec["startsAt"]
        if spec.get("endsAt"):
            item["endsAt"] = spec["endsAt"]
        item.update(schema_fields(item))
        entries.append(item)

    if len(entries) != 698:
        raise SystemExit(f"expected 698 entries, found {len(entries)}")
    OUT.mkdir(exist_ok=True)
    (OUT / "entries.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n")
    write_directory_csv(entries)
    print(f"wrote {len(entries)} entries (schemaVersion 2, no sheetRowId)")


if __name__ == "__main__":
    main()
