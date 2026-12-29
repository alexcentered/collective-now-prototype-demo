# Changelog

All notable public atlas releases for Collective Now are listed here. Dated folders under `versions/` are frozen after publish.

## Unreleased — next freeze (working latest at `/`)

- **Entries:** 798 (698 + 100 approved Dec 28 additions)
- **Master data:** [`data/`](data/) feeds the live site at `/`
- Adds Kartemquin Films (community submission) plus 99 Social Good Fund fiscally sponsored projects
- Public `fiscalSponsor` field with monochrome SGF badge, filter, and search (also applied to People's Hub, The Platform of Hope, and California Public Banking Alliance)
- Pin the top nav, search/lens toolbar, and filter panel so they stay in place while scrolling the directory
- Keep the mobile pinned stack shorter: one-row lenses, and an open Filters panel that scrolls with the page instead of covering the cards
- Does **not** cut a new frozen `versions/` folder yet — retarget and freeze after the versioning PR lands on `main`

## 2026-12 — December atlas

- **Date:** 2026-12-28
- **Entries:** 698
- **Path:** [`versions/2026-12/`](versions/2026-12/) (frozen snapshot; live `/` may be ahead until the next freeze)
- Merged the October review (670) with 28 December community submissions
- Audit fixes: readable logos, dark map, monochrome chrome, schema v2, synonym search, compact fold layout
- Boot hardening so optional `synonyms.json` failures cannot blank the directory

## 2026-10 — October review

- **Date:** 2026-10-31
- **Entries:** 670
- **Path:** [`versions/2026-10/`](versions/2026-10/)
- Merged-source taxonomy review with provisional domains/lenses
- In focus election resources and shared artwork manifest

## 2026-10-15 — Original website snapshot

- **Date:** 2026-10-15
- **Entries:** 367
- **Path:** [`versions/2026-10-15/`](versions/2026-10-15/)
- First published public directory snapshot from git history (`0732e2b`, with the approved Region-before-State filter order)
