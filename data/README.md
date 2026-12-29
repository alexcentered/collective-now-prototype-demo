# Master public data

Canonical public directory data for the latest atlas:

- `entries.json` — runtime records (no submitter names, WhatsApp notes, or sheet row IDs)
- `directory.csv` — downloadable export aligned with `entries.json`
- `synonyms.json` — role/offering search expansions

The site root reads copies of these files. `scripts/release.py` syncs `data/` into the root before snapshotting a frozen `versions/<id>/` release.
