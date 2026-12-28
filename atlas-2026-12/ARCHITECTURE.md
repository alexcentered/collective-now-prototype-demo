# Collective Now architecture plan

This atlas is a static public snapshot. The December 2026 version keeps that constraint and shapes the data so later sharing, proximity, and alert features can be added without rewriting the directory.

No real personal data belongs in this repository. Private records, locations, contacts, and emergency shares would live in a separate private store, never in the public GitHub Pages files.

## What this version already separates

| Concern | Public atlas now | Later private layer |
| --- | --- | --- |
| Directory records | `entries.json`, public fields only | Not published |
| Images | Local public logos and share images | Personal photos stay private |
| Saved entries | Browser `localStorage` on one device | Optional account sync |
| Location | Optional browser geolocation for nearest sort; not stored | Consented location shares |
| Sources | Generic source labels | Submitter identity stays out of the public repo |

## Entity model

Each record is an entity, not only an organization.

- `entityType`: `organization`, `person`, `resource`, or `event`
- `kind`: the public collection label already used by the directory
- `roles` and `offerings`: lists, so one person can be a healthcare professional, a reiki healer, and a mechanic. A search for wellness coach, healthcare, or healing can match any of those roles
- `domains`, `lenses`, `topics`: the current taxonomy, still provisional
- `visibility`: `public` in this snapshot. Private entities would never be written into `entries.json`

People are not given home addresses. A public person record, if published later, would carry only the roles and service area that person chose to share.

## Search

Search today is client-side and matches every word across name, summary, place, tags, roles, offerings, and categories. That is enough for a static atlas.

A later semantic index can sit beside the same fields: role synonyms (`healing`, `reiki`, `wellness coach`, `healthcare`) expand to the same offerings. The public site can keep a small synonym table; a hosted index would be optional and would still read only public fields.

## Place and proximity

- `latitude`, `longitude`, and `locationPrecision` are separate
- Current points are city-level and labeled approximate
- Nearest sort uses the browser location only for the current session
- A disaster view can later rank public resources by distance: shelter, generator, clinic, warming center
- what3words-style sharing, family location, and emergency location pings are private features. They need consent, expiry, and a private channel. They are not part of this static site

## Events and alerts

Dated records can carry `startsAt` and `endsAt`. The atlas already lists gatherings that have not ended.

A later alert feed can attach public notices to places: weather, closures, mutual-aid calls. Emergency contacts and ZIP-code watches are private subscriptions. The public atlas can show public alerts; it should not store who is watching whom.

## Hosting path

1. Now: static files on GitHub Pages, public data only
2. Next: a public read API or generated JSON, still with no private fields
3. Later: a separate private service for accounts, consented location, emergency contacts, and automatic shares

The public repository stays the atlas. Private operations stay out of git history.

## Automatic behavior, later

Some actions can run without a person opening the atlas: refresh public event end times, expire a location share, notify a chosen contact if a check-in is missed. Those jobs need authentication, audit logs, and an off switch. They should not be simulated with hidden data in this repository.
