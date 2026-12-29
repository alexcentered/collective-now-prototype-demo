# Frozen dated releases

Each folder under `versions/<id>/` is a **frozen** public release of the Collective Now atlas.

## Rules

- Do **not** edit files inside a published `versions/<id>/` folder after it is released.
- Bug fixes and new entries go into the repository root (latest) and `data/`, then a new dated release is cut with `scripts/release.py`.
- Compatibility shims at `/atlas-2026-12/` and `/review-2026-10/` redirect people to these folders and keep old JSON/CSV download paths working.

See [RELEASING.md](../RELEASING.md) and [versions.json](versions.json).
