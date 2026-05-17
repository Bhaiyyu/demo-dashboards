# Demo Dashboards — Handoff

A static, anonymized demo collection of six internal investment-office dashboards, branded as **"Blue Maple Foundation"** so it can be shared publicly (Netlify, portfolio site, recruiter links). All identifying names and figures are pseudonymized; all financial figures are jittered ±5–15%.

## What's in this folder

```
Demo Dashboards/
├── HANDOFF.md                  ← this file
├── index.html                  ← landing page (rich explainer + 6 cards)
├── performance.html            ← demo dashboard #1  (single-file static)
├── signoffs.html               ← demo dashboard #2  (single-file static)
├── private-recon.html          ← demo dashboard #3  (single-file static)
├── public-recon.html           ← demo dashboard #4  (single-file static)
├── dealflow/                   ← demo dashboard #5  (279-file static crawl)
├── canoe/                      ← demo dashboard #6  (frontend copy + JS shim)
├── *-guide.html                ← 6 dashboard guide pages (Why / Data / Features / How-to)
├── screenshots/                ← ~50 walkthrough screenshots
│
├── build_demos.py              ← generates 4 single-file dashboards (perf, signoffs, recons)
├── build_dealflow_demo.py      ← generates the dealflow folder
├── build_canoe_demo.py         ← generates the canoe folder
├── build_guides.py             ← generates index + 6 guide pages
├── take_screenshots.py         ← Playwright walkthrough capture for all 6
├── netlify.toml                ← deploy config
└── _dealflow_build/            ← scratch (anonymized DB + subprocess logs)
```

## Dashboards at a glance

| # | Dashboard | Demo URL | Source | Static pattern |
|---|---|---|---|---|
| 1 | Performance Report | `/performance.html` | `Performance Report/dashboard_static.html` | Post-process the existing static HTML, replace `SNAPSHOTS` JSON in-place with anonymized values |
| 2 | Recon Sign-offs | `/signoffs.html` | `Recon Dashboard/dashboard.html` | Same pattern; inline `signoffs.js` so the demo doesn't need an external script |
| 3 | Private Fund Recon | `/private-recon.html` | `Private Recon/` SQLite DB | Query the live SQLite, generate a from-scratch self-contained HTML with anonymized rows |
| 4 | Public Fund Recon | `/public-recon.html` | `Public Recon/` SQLite DB | Same pattern as private |
| 5 | Dealflow Tracker | `/dealflow/index.html` | `Dealflow Tracking/` FastAPI + SQLite | Anonymize a copy of the SQLite DB → spin up the live FastAPI on a side port → crawl every GET URL → patch internal links → save as static HTML |
| 6 | Canoe Documents | `/canoe/index.html` | `Canoe/frontend/` (JS app) | Generate synthetic API-response-shaped data → drop in a `fetch()` shim that intercepts `/api/*` → copy the original frontend unmodified |

## Build scripts

### `build_demos.py` — single-file dashboards (#1–#4)
Generates the 4 single-file dashboards. Reads source DBs, applies a shared `aname()` (mountain-themed pseudonym) + `ajitter()` (±5–15% deterministic jitter) and emits self-contained HTML. Fastest of the build scripts.

### `build_dealflow_demo.py` — dealflow snapshot (#5)
1. Copies `Dealflow Tracking/data/dealflow.db` → `_dealflow_build/dealflow_anon.db`
2. Renames managers, funds, users in-place (mountain prefixes + Office first names from the Sign-offs convention)
3. Seeds 30 fake meetings across ±50 days of today with the seven canonical `MEETING_TAGS` (Manager Meeting, Internal IC, Reference Call, DD Onsite, Quarterly Check-in, Fundraise Deadline, Other)
4. Boots the live FastAPI in a subprocess (`subprocess.Popen` of `_bootstrap.py`) pointed at the anonymized DB on port 8799
5. Crawls every GET URL: `/`, `/dashboard`, `/my-tasks`, `/calendar` (current month ±2), `/calendar/day` for every day with meetings, `/managers/{id}` × 33, `/funds/{id}` × 9, `/tasks/{id}` × 153, `/meetings/{id}/edit` × 30, `/meetings/new`
6. Patches internal links: `/managers/5` → `manager-5.html`, `/calendar?month=2026-05&selected=2026-05-13` → `calendar-2026-05-d2026-05-13.html`, etc.
7. Wraps modal-fragment pages (task detail + meeting forms) in a proper `<html>` shell with charset + Tailwind CDN (otherwise they render as raw HTML with mojibake)
8. Injects a small `PHASE_TALLY_JS` snippet into fund pages so the status-pill counters live-update when the user changes a task select (replaces the missing HTMX POST behavior)
9. Scrubs source-org brand text from sidebar → "Blue Maple Foundation"
10. Copies static assets into `dealflow/static/`

### `build_canoe_demo.py` — canoe API client (#6)
1. Generates 90 mountain-themed funds across 5 asset classes, 4 entities, 4 accounts
2. Generates 720 fake documents (Pass 1: every fund × top 7 doc types with `Complete` status; Pass 2: random fill)
3. Writes `canoe-demo-data.js` (one big `const CANOE_DEMO_DATA`)
4. Writes `canoe-demo-shim.js` — intercepts `window.fetch`, routes every `/api/*` call to baked data
5. Copies the entire `Canoe/frontend/` directory unmodified
6. Patches `index.html`: scrubs source-org branding, swaps logo for the blue maple leaf SVG, injects the data + shim scripts BEFORE `app.js`, adds `<meta http-equiv="Cache-Control" content="no-cache">` so browser refreshes pick up new builds
7. The shim's NL parser handles digit-to-Roman conversion ("Falcon group 5" → "Falcon Group V"), single-letter Roman tokens, and clears all other filters on Parse click so each query starts clean

### `build_guides.py` — landing + 6 guide pages
Generates `index.html` (grouped Investments-vs-Operations card grid) and one `*-guide.html` per dashboard with the four standard sections (Why / Data sources / Features / How to use). Pulls screenshots from `screenshots/`. ~155 KB total across all pages.

### `take_screenshots.py` — Playwright walkthrough
Boots a headless Chromium against http://localhost:8765 and captures ~50 step-by-step screenshots. Run after build scripts but before `build_guides.py`. The dev server (`python -m http.server 8765 --directory "Demo Dashboards"`) must be running.

## Re-run sequence

```powershell
# 1. Regenerate the four single-file dashboards
python build_demos.py

# 2. Regenerate the dealflow snapshot (needs port 8799 free)
python build_dealflow_demo.py

# 3. Regenerate the canoe demo
python build_canoe_demo.py

# 4. Refresh screenshots (dev server must be running on 8765)
python take_screenshots.py

# 5. Rebuild the landing + guide pages (after screenshots so figures are fresh)
python build_guides.py
```

A full rebuild from scratch takes ~3 minutes (dealflow's crawl dominates).

## Bugs I've already fixed — don't reintroduce

These have caused real time loss; future builds should keep the guard rails in.

| # | Bug | Fix |
|---|---|---|
| 1 | Unique constraint on `users.name` — multiple users hashed to the same Office first name | Walk users in deterministic order, claim names round-robin from the pool, fall back to `User {id}` if pool exhausted |
| 2 | Stuck zombie uvicorn subprocesses from failed builds held the anonymized DB locked | `_kill_stale_subprocesses()` at the top of `anonymize_db()` finds anything LISTENING on port 8799 and `taskkill /F`s it. The anon DB is also `unlink()`'d before re-copy so any leftover FD gets ENOENT |
| 3 | Hung HTTP requests with empty stdout — silently swallowed `KeyError` in Jinja2 templates | Subprocess stderr now writes to `_dealflow_build/_subprocess.stderr.log`. The trigger was using freeform tag names ("Intro", "Diligence") that aren't in the live app's `MEETING_TAGS` enum — must match the seven canonical labels |
| 4 | `ValueError: not enough values to unpack` on `/meetings/{id}/edit` | Python's sqlite3 auto-converter for `TIMESTAMP` columns calls `val.split(b" ")`. ISO-T format (`2026-05-14T10:30:00`) has no space and crashes. Use `strftime("%Y-%m-%d %H:%M:%S")` |
| 5 | Task detail pages rendered as raw HTML with mojibake | `task_modal.html` is a modal fragment with no `<html>` wrapper. Wrap it at write time in `_MODAL_SHELL` (DOCTYPE + charset + Tailwind CDN + app.css) for every file matched by `needs_wrapping(name)` (task, meeting-new, meeting-N-edit) |
| 6 | Phase-tab tally on fund pages didn't update when user changed a task status select | Status selects use HTMX → my demo rewrites POST to `#`. Inject `PHASE_TALLY_JS` into fund pages: listens for change events on `select[name="status_value"]`, re-counts visible selects, rewrites the active phase tab's counters + progress bar |
| 7 | Sidebar still showed source-org brand text | String replace in `rewrite_html` — both the sidebar tagline and the `<title>` suffix |
| 8 | Canoe browser cache served stale `index.html` referencing old shim version | Added `<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">` to canoe/index.html; cache-bust query string on `?v={timestamp}` script src |
| 9 | NL parser tied "Falcon Group" and "Falcon Group V" (single-letter Roman numerals filtered out) | Whitelist `i`, `v`, `x` as valid tokens in both the query and the fund-name tokenizer |
| 10 | NL parser conflicted with prior filter selections, returning 0 results | On Parse click (capture phase), wipe all 9 filter selects so each NL query starts clean. Also drop the doc-type pre-select from the initial-load seed |
| 11 | Falcon Group V had 1 random-status doc and got filtered out by the default `document_status=Complete` filter | Pass 1 of `build_documents` now guarantees every fund × top 7 doc types as `Complete` |

## Deployment to Netlify

The folder is set up for drag-and-drop deploy: the entire `Demo Dashboards/` folder is the publish root.

```toml
# netlify.toml
[build]
  publish = "."
  command = ""
```

After deploy, **only the static files are served** — none of the source `*.py` build scripts run on Netlify. Drag the folder into Netlify's "Deploy manually" zone and the site goes live in seconds. Total payload ~25 MB (dominated by the dealflow folder's 279 HTML files and the screenshots).

## Known limitations of the static demo

- **Dealflow:** No edits / saves / deletes (POST endpoints disabled). Status dropdowns and assignee selects visually change on click — `PHASE_TALLY_JS` keeps the tally in sync — but nothing persists past a page refresh.
- **Canoe:** Download button is wired to show a `disabled in demo` toast. NL parser is a JS-side toy that matches doc types, years, sponsors, and fund names (good enough for the demo queries, far less capable than the live Claude integration).
- **Performance Report / Sign-offs:** Both fully interactive (sign-offs persist to `localStorage` instead of the shared file).
- **Private / Public Recon:** Read-only by design; the scatter selectors and column picker are fully wired.
