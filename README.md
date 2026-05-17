# Blue Maple Foundation — Investment Operations Demos

A working portfolio of six internal investment-office dashboards, fully anonymized and rebuilt as static HTML so they can be browsed without a backend. Replaces Excel pivots, PDF squinting, and the back-and-forth emails that start with *"does this number look right to you?"*

![Landing page](screenshots/landing-hero.png)

## Live demo

Open [`index.html`](index.html) — or visit the hosted version (Netlify): **_link TBD_**

## The six dashboards

| | Dashboard | Audience | What it does |
|---|---|---|---|
| 1 | [Performance Report](performance.html) ([guide](performance-guide.html)) | Investment team | Quarterly performance roll-up across funds, with manager attribution and benchmark deltas |
| 2 | [Recon Sign-offs](signoffs.html) ([guide](signoffs-guide.html)) | Ops team | Period-end reconciliation sign-off tracker with threshold flags and stale-row detection |
| 3 | [Private Fund Recon](private-recon.html) ([guide](private-recon-guide.html)) | Ops team | Row-level reconciliation of private fund holdings between admin and accounting systems |
| 4 | [Public Fund Recon](public-recon.html) ([guide](public-recon-guide.html)) | Ops team | Same pattern as private, against public-fund holdings |
| 5 | [Dealflow Tracker](dealflow/index.html) ([guide](dealflow-guide.html)) | Investment team | Manager pipeline + meeting calendar + task tracker (279-page static crawl of the live FastAPI app) |
| 6 | [Canoe Documents](canoe/index.html) ([guide](canoe-guide.html)) | Ops team | Fund-document downloader with NL search (fetch-shim'd against baked synthetic data) |

Each dashboard has an accompanying guide page covering **Why / Data sources / Features / How to use**.

## How to view locally

```bash
python3 -m http.server 8765
# then open http://localhost:8765
```

No build step, no dependencies — every dashboard is self-contained HTML/JS/CSS.

## How it was built

The repo includes the Python build scripts that generate every dashboard from private source data. Source data is **not** included; the scripts expect specific sibling directories on the author's machine. They're published here for reference, not as a clone-and-run setup.

- [`build_demos.py`](build_demos.py) — single-file dashboards #1–#4 (post-processes existing static HTML or queries source SQLite)
- [`build_dealflow_demo.py`](build_dealflow_demo.py) — boots the live FastAPI app against an anonymized DB on a side port, crawls every GET URL, patches internal links to relative `.html`
- [`build_canoe_demo.py`](build_canoe_demo.py) — generates synthetic API-shaped data, drops in a `fetch()` shim that intercepts every `/api/*` call, copies the original frontend unmodified
- [`build_guides.py`](build_guides.py) — generates the landing page + six guide pages
- [`take_screenshots.py`](take_screenshots.py) — Playwright walkthrough capture across all six dashboards

Full build pipeline notes: [`HANDOFF.md`](HANDOFF.md).

## Anonymization

Everything identifying has been replaced:
- **Org**: source organization → *Blue Maple Foundation*
- **People**: real names → pool of "Office" first names (deterministic)
- **Managers / funds**: real entities → mountain-themed pseudonyms (Falcon Group, Glacier Capital, etc.)
- **Numbers**: every financial figure jittered ±5–15% (deterministic, seeded)
- **Logos**: original brand mark → inline blue maple-leaf SVG

No real names, AUMs, holdings, or correspondence appear anywhere in this repo.

## Deploy

Designed for static hosting. [`netlify.toml`](netlify.toml) is the deploy config; the entire folder can be dropped behind any static host (Netlify, GitHub Pages, S3+CloudFront, Vercel).
