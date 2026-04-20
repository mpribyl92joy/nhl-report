# NHL Results Workflow

## Objective
Produce a self-contained HTML report showing today's NHL game results — team logos, goal scorers with times, and the current standings table or playoff bracket.

## When to Use
Any time you need today's NHL scores. Works in preseason, regular season, playoffs, and offseason. No credentials or API keys required.

## Inputs
None. The workflow is self-contained.

## Execution Steps

### Step 1 — Fetch Scores
```
python tools/nhl_scores.py
```
Output: `.tmp/nhl_scores.json`

On failure: Check internet connectivity. The NHL API occasionally returns 503 during high load — wait 60 seconds and retry. If still failing, proceed to Step 2 and note in the report that score data is unavailable.

### Step 2 — Fetch Standings
```
python tools/nhl_standings.py
```
Output: `.tmp/nhl_standings.json`

On failure: Same retry guidance. If this step fails, `nhl_report.py` will still render the scores section and display a warning about missing standings.

### Step 3 — Generate HTML Report
```
python tools/nhl_report.py
```
Output: `.tmp/nhl_report.html`

On failure: Most common cause is malformed JSON from Step 1 or 2. Re-run the failing step and check for API error messages printed to stderr.

### Step 4 — Open Report
Open `.tmp/nhl_report.html` in a browser. Team logos load from the NHL CDN — an internet connection is required when viewing.

---

## Edge Case Decision Table

| Situation | Behavior |
|---|---|
| No games today | `game_count: 0` in JSON; HTML shows "No games scheduled today" |
| All games not yet started | Game cards show start time in UTC; no goal tables |
| Mix of live and finished games | Each card shows its own state independently |
| Game goes to OT/SO | Shown as "Final/OT" or "Final/SO"; goal listed with period "OT" or "SO" |
| Preseason games | Banner added noting standings are not meaningful |
| Playoffs active | Standings table replaced with playoff bracket |
| Offseason | Shows final standings with "Season Over" banner |
| API 403 | Tools use a browser User-Agent; if 403 persists, the NHL may have changed their API |
| API 503 / timeout | Tools retry once after 3 seconds, then exit with code 1 |
| Live game goals lagging | score/now goals array lags up to 60s; tool falls back to play-by-play if goals array is empty |

---

## Known API Quirks

- The NHL API (`api-web.nhle.com`) requires a browser-like User-Agent header. The default Python User-Agent returns 403.
- `gameState: "CRIT"` means a live late-game with a close score; it is treated the same as `"LIVE"`.
- Team logo SVGs at `assets.nhle.com/logos/nhl/svg/{ABBREV}_light.svg` load fine in `<img>` tags in a browser but will 403 if fetched server-side — the report tool uses `<img src>` tags only.
- The playoff bracket endpoint uses the 4-digit start year (e.g. `2025` for the 2025-26 season). `nhl_standings.py` computes this automatically from the current date (seasons start in September).
- `score/now` goals may lag 30–60 seconds behind live play. The tool calls play-by-play only as a fallback when the goals array is completely empty for a live game.

---

## Self-Improvement Notes

- `teamAbbrev` in the `goals[]` array from `score/now` is a plain string (e.g. `"TOR"`), not a dict — unlike some other team fields in the same API that use `{ "default": "..." }` format.
