# Collective Now directory prototype

Static public atlas on GitHub Pages. The site root always opens the **latest** release. Dated releases are frozen under `versions/`.

| Entry | URL |
| --- | --- |
| Latest atlas (698 entries) | https://alexcentered.github.io/collective-now-prototype-demo/ |
| Versions index | https://alexcentered.github.io/collective-now-prototype-demo/versions/ |
| December 2026 (frozen) | https://alexcentered.github.io/collective-now-prototype-demo/versions/2026-12/ |
| October 2026 review (frozen) | https://alexcentered.github.io/collective-now-prototype-demo/versions/2026-10/ |
| Original snapshot (frozen) | https://alexcentered.github.io/collective-now-prototype-demo/versions/2026-10-15/ |

Older paths `/atlas-2026-12/` and `/review-2026-10/` redirect to the frozen folders and keep JSON/CSV download shims.

## Run locally

```sh
git clone https://github.com/alexcentered/collective-now-prototype-demo.git
cd collective-now-prototype-demo
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/ for the latest atlas. A local HTTP server is required because the app fetches JSON.

## Validate

```sh
python3 scripts/verify_versions.py
python3 scripts/verify_atlas_2026_12.py
python3 scripts/verify_handoff.py
node --check app.js
node --check versions/2026-12/app.js
```

## Release

See [RELEASING.md](RELEASING.md) and [CHANGELOG.md](CHANGELOG.md). Master public data lives in [`data/`](data/). Cut a dated snapshot with `python3 scripts/release.py <id> ...`.

Privacy: never publish submitter names, raw WhatsApp notes, or internal spreadsheet row IDs.
