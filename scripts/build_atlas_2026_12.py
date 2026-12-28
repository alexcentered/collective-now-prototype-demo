#!/usr/bin/env python3
"""Build the atlas-2026-12 public snapshot from review-2026-10 plus the December submissions.

The submissions CSV is read from a path outside the repository. Only public fields are written.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "review-2026-10" / "entries.json"
OUT = ROOT / "atlas-2026-12"
CSV_IN = Path(__file__).resolve().parents[1] / "atlas-new-entries-public.csv"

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
        "image": None,
        "imageKind": "",
        "note": "No official logo or share image could be confirmed from a public page that loaded without a login wall.",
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
        "country": "Europe",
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
        "imageKind": "image",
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


def entity_type(kind, name):
    if kind == "artist" or name in {"Michael Mezz (Michael Mezzatesta)", "Pattie Gonia"}:
        return "person"
    if kind == "event":
        return "event"
    if kind in {"resource", "map", "media"}:
        return "resource"
    return "organization"


def roles_for(kind, topics, domains):
    roles = []
    if kind == "artist":
        roles.append("artist")
    if kind == "media":
        roles.append("publisher")
    if kind == "map":
        roles.append("directory")
    if kind == "event":
        roles.append("gathering")
    if kind == "community":
        roles.append("community")
    if kind == "organization":
        roles.append("organization")
    if kind == "resource":
        roles.append("resource")
    for topic in topics:
        roles.append(topic)
    for domain in domains:
        roles.append(domain)
    # Preserve order, drop duplicates.
    seen = set()
    out = []
    for role in roles:
        key = role.casefold()
        if key not in seen:
            seen.add(key)
            out.append(role)
    return out


def main():
    review = json.loads(REVIEW.read_text())
    original_slugs = {entry["slug"] for entry in json.loads((ROOT / "entries.json").read_text())}
    manifest = json.loads((ROOT / "assets" / "manifest.json").read_text())
    entries = []
    for entry in review:
        item = dict(entry)
        item["addedAt"] = "2026-10-15" if entry["slug"] in original_slugs else "2026-10-31"
        item["entityType"] = entity_type(entry["kind"], entry["name"])
        item["roles"] = roles_for(entry["kind"], entry.get("topics") or [], entry.get("domains") or [])
        item["offerings"] = list(entry.get("topics") or [])
        item["visibility"] = "public"
        item["locationPrecision"] = "city" if entry.get("latitude") is not None else "unknown"
        local = manifest.get(entry["slug"])
        if local:
            item["image"] = "media/art/" + Path(local).name
        elif entry.get("imageUrl"):
            item["image"] = None
        else:
            item["image"] = None
        entries.append(item)

    with CSV_IN.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 28:
        raise SystemExit(f"expected 28 submissions, found {len(rows)}")

    existing_slugs = {entry["slug"] for entry in entries}
    csv_rows = []
    for row in rows:
        spec = NEW[row["Sheet Row ID"]]
        if spec["slug"] in existing_slugs:
            raise SystemExit("duplicate slug " + spec["slug"])
        city = row["City"].strip()
        state = row["State"].strip()
        country = spec.get("country") or row["Country"].strip()
        lat = lon = None
        region = ""
        precision = "unknown"
        if (city, state) in PLACES:
            lat, lon, region = PLACES[(city, state)]
            precision = "city"
        elif (city, "") in PLACES:
            lat, lon, region = PLACES[(city, "")]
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
            "sheetRowId": row["Sheet Row ID"].strip(),
            "entityType": entity_type(row["Collection"].strip(), row["Name"].strip()),
            "roles": roles_for(row["Collection"].strip(), topics, domains),
            "offerings": topics,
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
        entries.append(item)
        csv_rows.append(row)

    if len(entries) != 698:
        raise SystemExit(f"expected 698 entries, found {len(entries)}")
    OUT.mkdir(exist_ok=True)
    (OUT / "entries.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n")

    headers = [
        "Name", "Collection", "Website", "City", "State", "Country", "Original tags",
        "AI Suggested — Detailed Taxonomy (13)", "AI Suggested — Broad Taxonomy (5)",
        "Category review status", "Sources", "Added date", "Sheet Row ID", "Slug",
    ]
    source_labels = {
        "existing-directory": "Existing public directory",
        "master-spreadsheet": "Master organization list",
        "airtable-directory": "Airtable Social Justice Directory",
        "election-curation": "Reviewed election resources",
        "community-submissions": "Community submissions (Dec 2026)",
    }
    with (OUT / "directory.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        by_slug = {entry["slug"]: entry for entry in entries}
        # Keep review order, then the 28 new rows in submission order.
        for entry in entries:
            if entry["slug"] in {NEW[r["Sheet Row ID"]]["slug"] for r in rows}:
                continue
            writer.writerow([
                entry["name"], entry["kind"], entry.get("websiteUrl") or "", entry.get("city") or "",
                entry.get("state") or "", entry.get("country") or "",
                "; ".join(entry.get("topics") or []),
                "; ".join(entry.get("domains") or []) or "Needs review",
                "; ".join(entry.get("lenses") or []) or "Needs review",
                entry.get("categoryStatus") or "",
                "; ".join(source_labels[s] for s in entry.get("sources") or []),
                entry["addedAt"], "", entry["slug"],
            ])
        for row in rows:
            spec = NEW[row["Sheet Row ID"]]
            writer.writerow([
                row["Name"], row["Collection"], row["Website"], row["City"], row["State"], row["Country"],
                row["Original tags"], row["AI Suggested — Detailed Taxonomy (13)"],
                row["AI Suggested — Broad Taxonomy (5)"], row["Category review status"], row["Sources"],
                row["Added date"], row["Sheet Row ID"], spec["slug"],
            ])
    print(f"wrote {len(entries)} entries")


if __name__ == "__main__":
    main()
