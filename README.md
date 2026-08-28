# Football Fan Dashboard — Backend Project Summary

**Stack:** FastAPI · SQLModel (SQLite) · API-Football · Python `requests`
**Club focus:** Al-Nassr FC (API-Football team ID: `2939`)

---

## Overview

A backend service that pulls live football data (teams, players, fixtures) from the
API-Football API, cleans and stores it in a local SQLite database, and serves it
through a self-built REST API. Built as an applied project to practice consuming
external APIs, building your own API, database persistence, and relational data
modeling.

---

## Data Models

### `Team`
Stores club info synced from API-Football.

| Field | Type | Notes |
|---|---|---|
| `id` | int | Local primary key |
| `api_football_id` | int | External ID, used to match/re-sync |
| `name` | str | |
| `country` | str | |
| `founded` | int | |
| `logo_url` | str | |
| `venue_name` | str | |
| `venue_city` | str | |
| `venue_capacity` | int | |

### `Player`
Stores squad info for a synced team.

| Field | Type | Notes |
|---|---|---|
| `id` | int | Local primary key |
| `api_football_id` | int | |
| `name`, `age`, `nationality`, `photo_url`, `position` | | |
| `team_id` | int | Foreign key → `Team.id` (**local** ID, not API-Football's) |
| `appearances`, `goals`, `assists` | int | Nullable source fields defaulted to `0` |

Uses `statistics[0]` from the API response (primary competition) as the stat source.

### `Fixture`
Stores match data. **Denormalized by design** — opponent team info (name/logo) is
stored directly on the fixture instead of requiring a full `Team` row for every
opponent ever played. This was a deliberate trade-off: relationally "impure" but
practical for a dashboard that just needs to display "Team A vs Team B" without
syncing every club Al-Nassr has ever faced.

| Field | Type | Notes |
|---|---|---|
| `id` | int | Local primary key |
| `api_football_id` | int | |
| `date`, `status`, `league` | str | |
| `venue` | str \| None | Nullable — some fixtures (e.g. friendlies) have no venue |
| `home_team_name`, `home_team_logo` | str | |
| `away_team_name`, `away_team_logo` | str | |
| `home_goals`, `away_goals` | int \| None | Nullable — unplayed fixtures have no score |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/teams/sync/{team_name}` | Fetch a team by name from API-Football, save/return it |
| GET | `/teams` | List all synced teams |
| POST | `/players/sync/{team_id}` | Fetch a team's squad (API-Football team ID), save/return |
| GET | `/players` | List all synced players |
| POST | `/fixtures/sync/{team_id}` | Fetch a team's fixtures (season 2024, free-tier limit), save/return |
| GET | `/fixtures` | List all synced fixtures |

`team_id` in the player/fixture sync routes refers to **API-Football's** team ID
(e.g. `2939` for Al-Nassr) — required because that's what their API expects for
those lookups.

---

## Key Lessons Applied

- **External ID vs. local ID translation** — `Player.team_id` must reference your
  own `Team.id`, not API-Football's ID. Required looking up the local `Team` row
  via `api_football_id` before saving.
- **Nullable real-world data** — fields like `venue`, `home_goals`/`away_goals`,
  and player stat fields can legitimately be `None` (unplayed fixture, missing
  data) and must be modeled as optional rather than defaulted or assumed present.
- **Denormalization as a deliberate choice** — `Fixture` intentionally skips a
  strict foreign-key relationship to `Team` for opponents, favoring simplicity
  and completeness of match data over relational strictness.
- **Debugging from a real traceback** — diagnosed a `NOT NULL constraint failed`
  error by reading the SQLAlchemy traceback down to the exact failing row/field,
  rather than guessing.

---

## Known Gaps / Next Steps

1. **Duplicate prevention** — re-running a sync endpoint currently creates
   duplicate rows; no "upsert" or existence check yet.
2. **Combined views** — no endpoint yet that returns a team with its players and
   fixtures together in one response (planned, same pattern as the
   `StudentWithBranch` exercise).
3. **Frontend** — backend only; no UI yet.
4. **Deployment** — currently local only (`localhost`); not yet hosted.
5. Intended to be carried into **Google Antigravity** for frontend build-out,
   using briefing docs (API key security practices, phased build plan).