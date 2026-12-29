# Master public data

Canonical public directory data for the latest atlas:

- `entries.json` — runtime records (no submitter names, WhatsApp notes, sheet row IDs, atlas-fit scores, or image scrape notes)
- `directory.csv` — downloadable export aligned with `entries.json`
- `synonyms.json` — role/offering search expansions

Public records may include optional `fiscalSponsor` (currently `Social Good Fund` or null). Internal review fields stay out of these files.

The site root reads copies of these files. `scripts/release.py` syncs `data/` into the root before snapshotting a frozen `versions/<id>/` release. Working latest may advance ahead of the newest frozen release until the next freeze.
