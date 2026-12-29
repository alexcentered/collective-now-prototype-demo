# Releasing a Collective Now atlas version

The GitHub Pages site serves `main` from the repository root.

## Layout

| Path | Role |
| --- | --- |
| `/` | **Latest** atlas UI + public data |
| `/data/` | Canonical master public data (`entries.json`, `directory.csv`, `synonyms.json`) |
| `/versions/<id>/` | **Frozen** dated release (never edit after publish) |
| `/versions/` | Versions index page + `versions.json` catalog |
| `/atlas-2026-12/`, `/review-2026-10/` | Compatibility redirects + download shims |

## Working latest vs frozen

The repository root (`/`) and `data/` are the **working latest**. They may move ahead of the newest frozen folder under `versions/` (for example after adding Social Good Fund entries to reach 798 before the next freeze). Do not edit published `versions/<id>/` folders to catch up — cut a new release instead.

## Cut a new release

1. Update public records in `data/` (and the root app if UI changes are needed).
2. Run verification:

```sh
python3 scripts/verify_versions.py
python3 scripts/verify_atlas_2026_12.py
python3 scripts/verify_handoff.py
node --check app.js
node --check versions/2026-12/app.js
```

3. Snapshot:

```sh
python3 scripts/release.py 2027-01 \
  --date 2027-01-15 \
  --title "January atlas" \
  --summary "One-line public summary of what changed."
```

4. Open a PR. After merge to `main`, create the annotated tag (commands are also printed by `release.py`):

```sh
git tag -a version-2027-01 -m "Collective Now atlas 2027-01"
git push origin version-2027-01
```

Do **not** rewrite files under an already-published `versions/<id>/`.

## Local preview

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open:

- Latest: http://127.0.0.1:8000/
- Versions: http://127.0.0.1:8000/versions/
- Redirect: http://127.0.0.1:8000/atlas-2026-12/#/directory?q=philly

## PR preview

This repository has no separate preview host. For a PR, check out the branch and use the local static server above, or enable GitHub Pages from a non-`main` branch only if the owner chooses to. Do not change branch protection from the agent workflow.

## Recommended repository settings (manual)

- Require PR reviews before merging to `main`
- Require the `verify` GitHub Actions check to pass
- Restrict who can push to `main`
- Delete head branches on merge (optional)
- Create GitHub Releases from the annotated `version-*` tags after a release PR merges
