# Collective Now architecture plan

This atlas is a static public snapshot. The December 2026 version keeps that constraint and shapes the data so later sharing, proximity, and alert features can be added without rewriting the directory.

No real personal data belongs in this repository. Private records, locations, contacts, and emergency shares would live in a separate private store, never in the public GitHub Pages files.

## Schema version

Public records use `schemaVersion: 2`.

| Field | Purpose |
| --- | --- |
| `entityType` | `organization`, `person`, `resource`, `media`, `community`, or `event` |
| `roles` | What someone or a group can be searched as (distinct from raw topics) |
| `offerings` | What they provide; topics and domains mapped into searchable offerings |
| `postalCode` | Nullable ZIP/postal placeholder for later emergency-contact views |
| `serviceArea` / `coverageZips` | Empty public arrays ready for coverage data |
| `emergencyCapabilities` / `disasterCategories` | Derived public capability tags such as shelter, clinic, mutual aid |
| `locationCode` | Nullable placeholder for a grid or three-word location reference |
| `hubType` | Optional local-hub label when the public record names a library, bookstore, farm, pantry, or similar |
| `relationships` | Inferred public links only, with an explicit label such as `Inferred · same city` |
| `alertScope` / `status` | Placeholder alert scope and listing status (`listed`, `active`, `past`) |
| `visibility` | `public` in this snapshot |
| `locationPrecision` | `city` or `unknown` |
| `updatedAt` / `addedAt` | Recency values for sorting |
| `fiscalSponsor` | Optional public sponsor label. `Social Good Fund` marks fiscally sponsored projects; shown as a small monochrome **SGF** badge (not a logo) and available as a filter/search term |

Internal spreadsheet row IDs, atlas-fit scores, fit reasons, image scrape URLs, and image notes are not published.

## Search and synonyms

`synonyms.json` expands related role queries. Searching `wellness coach`, `healthcare`, `reiki`, or `healing` can surface the same person or offering set when those roles exist on the record.

Roles and offerings are stored separately from the original tags so semantic search can grow without erasing provenance.

Fiscal sponsorship is searchable (`Social Good Fund`, `SGF`, `fiscally sponsored`) and filterable via **Fiscally sponsored by Social Good Fund**. Cards, list rows, and detail pages show a subtle monochrome SGF mark when `fiscalSponsor` is set.

## Relationships and local hubs

- Relationships are inferred from shared city or shared topics and labeled as inferred
- Partnerships and people links are never invented
- Map markers can highlight local hubs when `hubType` is present
- Rapid-response view narrows to emergency capability tags and related public language

## Place and proximity

- `latitude`, `longitude`, and `locationPrecision` are separate
- Current points are city-level and labeled approximate
- Nearest sort uses browser location only for the current session
- Marker fan-out at higher zoom keeps co-located city entries selectable

## Events and alerts

Dated records can carry `startsAt` and `endsAt`. Past events are badged and demoted in the default atlas sort. A later alert feed can attach public notices to places without storing who is watching whom.

## Hosting path

1. Now: static files on GitHub Pages, public data only
2. Next: a public read API or generated JSON, still with no private fields
3. Later: a separate private service for accounts, consented location, emergency contacts, and automatic shares

The public repository stays the atlas. Private operations stay out of git history.
