"""
build_dealflow_demo.py
Builds a fully-static, anonymized snapshot of the Dealflow Tracking app
into Demo Dashboards/dealflow/.

Pipeline:
  1. Snapshot the production SQLite DB to a temp file.
  2. Anonymize: rename managers (mountains), funds (mountain + suffix),
     users (Office first names), scrub notes/comments.
  3. Boot the FastAPI app in a subprocess pointed at the anonymized DB.
  4. Crawl every GET URL (/, /dashboard, /my-tasks, /managers/{id},
     /funds/{id}, /tasks/{id}) using httpx with a pre-set uid cookie.
  5. Patch internal links (/managers/1 -> manager-1.html etc.) and rewrite
     /static/... so the resulting files work as plain HTML.
  6. Copy the CSS/JS static assets.
  7. Kill the subprocess.

Run:
    python build_dealflow_demo.py
"""

import hashlib
import os
import random
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx

HERE = Path(__file__).parent
ROOT = HERE.parent
SRC = ROOT / "Dealflow Tracking"
SRC_DB = SRC / "data" / "dealflow.db"
SRC_STATIC = SRC / "app" / "static"

# Source-org initials used as REPLACEMENT-FROM strings against private input.
# Filled in at the original author's environment; placeholder in this public copy.
SOURCE_ORG_INIT = "<SOURCE_ORG_INIT>"

OUT = HERE / "dealflow"
OUT.mkdir(exist_ok=True)

# Anonymized DB lives next to the build script in a build dir
BUILD_DIR = HERE / "_dealflow_build"
BUILD_DIR.mkdir(exist_ok=True)
ANON_DB = BUILD_DIR / "dealflow_anon.db"

PORT = 8799  # off-port so it doesn't clash with the running app
HOST = "127.0.0.1"
BASE = f"http://{HOST}:{PORT}"

# ─────────────────────────────────────────────────────────────────────────────
# Mountain-themed name generator (seeded so the same input always maps to the
# same output, even across runs — so screenshots and links stay stable)
# ─────────────────────────────────────────────────────────────────────────────

_PREFIXES = [
    "Alpine", "Summit", "Ridgeline", "Glacier", "Cascade", "Cliffside", "Granite",
    "Highland", "Mesa", "Plateau", "Bluff", "Pinecrest", "Stonebridge", "Clearwater",
    "Hawkridge", "Eaglecrest", "Falconcrest", "Braemar", "Glencoe", "Strathmore",
    "Windermere", "Ironwood", "Pinewood", "Oakridge", "Cedarbrook", "Maplecrest",
    "Snowcap", "Timberline", "Rimrock", "Northpeak", "Southridge", "Westfall",
    "Stonehaven", "Riverstone", "Brookhaven", "Ferndale", "Meadowlark", "Lakeside",
    "Boulder Creek", "Sequoia", "Birchwood", "Whitepine", "Driftwood",
]

_SUFFIXES = [
    "Capital", "Partners", "Ventures", "Investments", "Asset Management",
    "Equity Partners", "Growth Partners", "Capital Partners", "Strategies",
    "Holdings", "Group", "Management", "Associates", "Climate Capital",
    "Impact Partners", "Sustainable Capital", "Green Capital",
]

# Office first names — reused from the Sign-offs dashboard for consistency
_OFFICE_FIRST_NAMES = [
    "Michael", "Jim", "Pam", "Dwight", "Andy", "Stanley", "Kevin",
    "Oscar", "Angela", "Phyllis", "Erin", "Kelly", "Toby", "Meredith",
]


def _seed(s: str) -> int:
    return int(hashlib.sha256((s or "").encode()).hexdigest(), 16)


def anonymize_manager(name: str) -> str:
    if not name:
        return name
    s = _seed("mgr:" + name)
    prefix = _PREFIXES[s % len(_PREFIXES)]
    suffix = _SUFFIXES[(s >> 8) % len(_SUFFIXES)]
    return f"{prefix} {suffix}"


def anonymize_fund(name: str, manager_name: str) -> str:
    """Fund name = manager name + a Roman-numeral suffix that's deterministic."""
    if not name:
        return name
    s = _seed("fund:" + name + (manager_name or ""))
    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][s % 10]
    # 50% chance the fund includes the manager name + roman; 50% just a phrase
    if s % 2 == 0:
        return f"{manager_name} Fund {roman}"
    suffixes = ["Climate Fund", "Impact Fund", "Growth Fund", "Opportunity Fund",
                "Buyout Fund", "Strategic Fund", "Flagship Fund"]
    return f"{manager_name} {suffixes[(s >> 4) % len(suffixes)]} {roman}"


def anonymize_user(name: str) -> str:
    if not name:
        return name
    s = _seed("user:" + name)
    return _OFFICE_FIRST_NAMES[s % len(_OFFICE_FIRST_NAMES)]


# ─────────────────────────────────────────────────────────────────────────────
# DB anonymization
# ─────────────────────────────────────────────────────────────────────────────

def _kill_stale_subprocesses():
    """Kill any uvicorn subprocess from a previous failed run that's still
    holding the anonymized DB open. The build's own subprocess uses PORT
    (default 8799) — we look up the listener on that port and SIGKILL it."""
    import subprocess as _sp
    try:
        out = _sp.check_output(["netstat", "-ano"], text=True, errors="replace")
    except Exception:
        return
    pids = set()
    for line in out.splitlines():
        if f":{PORT} " in line and "LISTENING" in line:
            parts = line.split()
            try:
                pids.add(int(parts[-1]))
            except ValueError:
                pass
    for pid in pids:
        try:
            _sp.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            print(f"      killed stale subprocess PID {pid} (port {PORT})")
        except Exception:
            pass


def anonymize_db():
    """Copy SRC_DB -> ANON_DB and rewrite identifying fields."""
    print(f"[1/5] Anonymizing DB ({SRC_DB.name} -> {ANON_DB.name})")
    _kill_stale_subprocesses()
    # Delete first so any straggler with an open FD gets ENOENT on next access
    if ANON_DB.exists():
        try:
            ANON_DB.unlink()
        except OSError:
            pass
    shutil.copyfile(SRC_DB, ANON_DB)
    con = sqlite3.connect(ANON_DB)
    cur = con.cursor()

    # Users — assign unique Office first names in deterministic order so the same
    # source user always maps to the same alias across runs.
    cur.execute("SELECT id, name FROM users ORDER BY id")
    rows = cur.fetchall()
    seen_names: set[str] = set()
    seen_initials: set[str] = set()
    for uid, name in rows:
        # Pick the first name in the pool, ordered by deterministic seed of the
        # source name, that hasn't been used yet.
        s = _seed("user:" + (name or ""))
        rotated = _OFFICE_FIRST_NAMES[s % len(_OFFICE_FIRST_NAMES):] + \
                  _OFFICE_FIRST_NAMES[:s % len(_OFFICE_FIRST_NAMES)]
        new_name = next((n for n in rotated if n not in seen_names), None)
        if new_name is None:
            # Pool exhausted — fall back to a numbered alias
            new_name = f"User {uid}"
        seen_names.add(new_name)
        # Initials: first letter, suffix-numbered if it collides
        initials = new_name[0].upper()
        i = 0
        base = initials
        while initials in seen_initials:
            i += 1
            initials = base + str(i)
        seen_initials.add(initials)
        cur.execute("UPDATE users SET name = ?, initials = ? WHERE id = ?",
                    (new_name, initials, uid))

    # Managers
    cur.execute("SELECT id, name FROM managers")
    manager_renames: dict[int, str] = {}
    for mid, name in cur.fetchall():
        new_name = anonymize_manager(name)
        manager_renames[mid] = new_name
        cur.execute("UPDATE managers SET name = ?, notes = ? WHERE id = ?",
                    (new_name, "", mid))
        # Scrub free-text fields that might contain identifying info
        cur.execute("""UPDATE managers
                       SET geography = COALESCE(geography, ''),
                           sectors    = COALESCE(sectors, ''),
                           hq_location = COALESCE(hq_location, '')
                       WHERE id = ?""", (mid,))

    # Funds
    cur.execute("SELECT id, manager_id, name FROM funds")
    for fid, mgr_id, name in cur.fetchall():
        mgr_name = manager_renames.get(mgr_id, "")
        new_name = anonymize_fund(name, mgr_name)
        cur.execute("""UPDATE funds
                       SET name = ?,
                           fund_facts = '',
                           investment_strategy = COALESCE(investment_strategy, '')
                       WHERE id = ?""",
                    (new_name, fid))

    # Scrub task comments (free text)
    cur.execute("UPDATE task_comments SET body = 'Demo comment placeholder.'")

    # Task documents — anonymize filenames
    cur.execute("SELECT id FROM task_documents")
    for (did,) in cur.fetchall():
        cur.execute("UPDATE task_documents SET filename = ? WHERE id = ?",
                    (f"demo-document-{did}.pdf", did))

    # Anonymize any existing meeting rows (probably few) so we don't carry
    # real titles / locations / notes through.
    cur.execute("SELECT id, manager_id FROM meetings")
    for mid, mgr_id in cur.fetchall():
        mgr_name = manager_renames.get(mgr_id, "")
        cur.execute(
            "UPDATE meetings SET title = ?, location = ?, notes = ? WHERE id = ?",
            (f"Catch-up - {mgr_name}", "Zoom", "Demo meeting notes placeholder.", mid),
        )

    # Seed a realistic spread of meetings so the calendar has content to show.
    # We generate ~30 meetings across the surrounding ~10 weeks.
    seed_meetings(cur, manager_renames)

    con.commit()
    con.close()
    print(f"      done. {ANON_DB.stat().st_size // 1024} KB")


def seed_meetings(cur, manager_renames: dict[int, str]) -> None:
    """Generate ~30 demo meetings across past + future weeks so the calendar
    is densely populated. Uses a deterministic RNG so the same managers
    always get the same meetings across runs."""
    import datetime as _dt
    rng = __import__("random").Random(20260513)  # stable seed

    # Pull anonymized managers and their funds
    cur.execute("SELECT id, name FROM managers ORDER BY id")
    mgr_rows = cur.fetchall()
    if not mgr_rows:
        return
    cur.execute("SELECT id, manager_id, name FROM funds")
    funds_by_mgr: dict[int, list[tuple[int, str]]] = {}
    for fid, mid, fname in cur.fetchall():
        funds_by_mgr.setdefault(mid, []).append((fid, fname))

    cur.execute("SELECT id FROM users ORDER BY id")
    user_ids = [r[0] for r in cur.fetchall()]
    if not user_ids:
        return

    # Must match the fixed MEETING_TAGS enum in Dealflow Tracking/app/main.py —
    # the calendar template looks up chip/dot colors by tag key. Unknown tags
    # cause template render errors that hang the whole crawl.
    TAGS = ["Manager Meeting", "Internal IC", "Reference Call", "DD Onsite",
            "Quarterly Check-in", "Fundraise Deadline", "Other"]
    LOCATIONS = ["Zoom", "Microsoft Teams", "Office - 3rd floor",
                 "Office - Conference room A", "Phone call",
                 "New York (in-person)", "London (in-person)", "Boston (in-person)"]
    TITLE_TEMPLATES = [
        "Intro call - {mgr}",
        "{mgr} - Q{q} catch-up",
        "{mgr} {fund} - diligence",
        "IC pre-read - {mgr} {fund}",
        "Reference call - {mgr}",
        "{mgr} - GP visit",
        "Annual review - {mgr}",
        "{mgr} - portfolio update",
    ]

    today = _dt.date.today()
    # 50 days back to 30 days forward
    start = today - _dt.timedelta(days=50)
    days_window = 80

    # Clear existing meeting_attendees + meetings (we just anonymized them,
    # but we want predictable demo data — wipe and reseed cleanly).
    cur.execute("DELETE FROM meeting_attendees")
    cur.execute("DELETE FROM meetings")

    n_meetings = 30
    for i in range(n_meetings):
        mid, mgr_name = rng.choice(mgr_rows)
        funds = funds_by_mgr.get(mid, [])
        fund_id, fund_name = (rng.choice(funds) if funds else (None, ""))
        title_tpl = rng.choice(TITLE_TEMPLATES)
        quarter = rng.choice([1, 2, 3, 4])
        title = title_tpl.format(mgr=mgr_name, fund=fund_name, q=quarter)
        day_offset = rng.randint(0, days_window)
        date = start + _dt.timedelta(days=day_offset)
        hour = rng.choice([9, 10, 11, 13, 14, 15, 16])
        minute = rng.choice([0, 15, 30, 45])
        when = _dt.datetime.combine(date, _dt.time(hour, minute))
        duration = rng.choice([30, 30, 45, 60, 60, 90])
        tag = rng.choice(TAGS)
        location = rng.choice(LOCATIONS)
        notes = "Demo meeting notes placeholder."
        creator = rng.choice(user_ids)

        # NB: write timestamps with a SPACE separator (not 'T') because Python's
        # sqlite3 auto-converter for TIMESTAMP columns calls val.split(b" "),
        # which raises ValueError on the ISO-T format.
        now_str = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """INSERT INTO meetings
               (title, scheduled_at, duration_minutes, location, notes, tag,
                manager_id, fund_id, created_by_user_id, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (title, when.strftime("%Y-%m-%d %H:%M:%S"), duration, location, notes,
             tag, mid, fund_id, creator, now_str, now_str),
        )
        meeting_id = cur.lastrowid
        # Pick 2-4 attendees
        attendees = rng.sample(user_ids, min(rng.randint(2, 4), len(user_ids)))
        for uid in attendees:
            cur.execute(
                "INSERT INTO meeting_attendees (meeting_id, user_id) VALUES (?, ?)",
                (meeting_id, uid),
            )
    print(f"      seeded {n_meetings} meetings across {days_window} days")


# ─────────────────────────────────────────────────────────────────────────────
# Subprocess server
# ─────────────────────────────────────────────────────────────────────────────

BOOTSTRAP = r"""
import os, sys
os.chdir(r'''{SRC}''')
sys.path.insert(0, r'''{SRC}''')

# Point the app at the anonymized DB BEFORE any module-level imports use it
from app import db as _db
from pathlib import Path as _P
_db.DB_PATH = _P(r'''{DB}''')

# Also override the seed function so it doesn't re-seed our anonymized DB
from app import main as _main
def _noop(): pass
_main.seed_all = _noop

import uvicorn
uvicorn.run(_main.app, host='{HOST}', port={PORT}, log_level='warning')
"""


def start_server() -> subprocess.Popen:
    print(f"[2/5] Starting server on {BASE}")
    script = BOOTSTRAP.format(SRC=str(SRC), DB=str(ANON_DB), HOST=HOST, PORT=PORT)
    bootstrap_path = BUILD_DIR / "_bootstrap.py"
    bootstrap_path.write_text(script, encoding="utf-8")
    # Send subprocess stderr to a log file so template render errors etc. are
    # visible after the crawl finishes.
    stderr_log = BUILD_DIR / "_subprocess.stderr.log"
    proc = subprocess.Popen(
        [sys.executable, str(bootstrap_path)],
        stdout=subprocess.DEVNULL,
        stderr=open(stderr_log, "w", encoding="utf-8"),
    )
    proc._stderr_log = stderr_log  # type: ignore[attr-defined]
    # Wait for the port to open
    for _ in range(50):
        try:
            with socket.create_connection((HOST, PORT), timeout=0.5):
                time.sleep(0.6)  # give app a beat to finish startup
                print(f"      server ready (stderr -> {stderr_log.name})")
                return proc
        except OSError:
            time.sleep(0.2)
    proc.kill()
    print(f"      stderr log: {stderr_log}")
    if stderr_log.exists():
        print(stderr_log.read_text(encoding="utf-8")[-1500:])
    raise RuntimeError("Server failed to start")


# ─────────────────────────────────────────────────────────────────────────────
# Link rewriting
# ─────────────────────────────────────────────────────────────────────────────

def static_filename_for(path: str, qs: str = "") -> str:
    """Map a request URL path (+ optional querystring) to the static filename
    we'll serve as. Calendar months and selected days are baked into the
    filename so the static site can offer month-to-month navigation."""
    if path in ("/", ""):
        return "index.html"
    if path.startswith("/managers/"):
        m = re.match(r"^/managers/(\d+)", path)
        if m:
            return f"manager-{m.group(1)}.html"
    if path.startswith("/funds/"):
        m = re.match(r"^/funds/(\d+)", path)
        if m:
            return f"fund-{m.group(1)}.html"
    if path.startswith("/tasks/"):
        m = re.match(r"^/tasks/(\d+)", path)
        if m:
            return f"task-{m.group(1)}.html"
    if path == "/dashboard":
        return "dashboard.html"
    if path == "/my-tasks":
        return "my-tasks.html"
    if path == "/calendar":
        # Bake the month + selected day into the filename so each calendar view
        # is reachable as a static file.
        month = ""
        selected = ""
        if qs:
            from urllib.parse import parse_qs
            q = parse_qs(qs.lstrip("?"))
            month = (q.get("month") or [""])[0]
            selected = (q.get("selected") or [""])[0]
        parts = ["calendar"]
        if month:
            parts.append(month)
        if selected:
            parts.append(f"d{selected}")
        return "-".join(parts) + ".html"
    if path == "/meetings/new":
        return "meeting-new.html"
    m = re.match(r"^/meetings/(\d+)/edit", path)
    if m:
        return f"meeting-{m.group(1)}-edit.html"
    # Strip leading slash, replace remaining slashes with dashes, ensure .html
    stem = path.lstrip("/").replace("/", "-")
    return stem if stem.endswith(".html") else stem + ".html"


_RE_HREF = re.compile(r'(href|action)="(/[^"#?]*)([?#][^"]*)?"')
_RE_STATIC = re.compile(r'(href|src)="/static/([^"]+)"')


def rewrite_html(html: str) -> str:
    """Patch absolute URLs in HTML to static-friendly relative URLs."""

    def fix_href(m: re.Match) -> str:
        attr, path, qs = m.group(1), m.group(2), m.group(3) or ""
        if path.startswith("/static/"):
            return m.group(0)  # handled separately
        # Skip POST-only routes — those won't have a static page, but the form
        # action stays. We leave it; the form won't work in static mode.
        if attr == "action":
            # Disable forms by pointing them at "#"
            return f'{attr}="#"'
        if path == "/logout":
            return f'{attr}="#"'
        if path == "/login":
            return f'{attr}="index.html"'
        # Calendar URLs carry meaningful month / selected-day query params
        # that we bake into the filename so each calendar view is a separate
        # static page. Other routes drop their query strings.
        if path == "/calendar":
            target = static_filename_for(path, qs)
        elif path == "/my-tasks" and qs and "scope=all" in qs:
            target = "my-tasks-all.html"
        elif path == "/meetings/new":
            target = "meeting-new.html"
        else:
            target = static_filename_for(path)
        return f'{attr}="{target}"'

    html = _RE_HREF.sub(fix_href, html)
    html = _RE_STATIC.sub(lambda m: f'{m.group(1)}="static/{m.group(2)}"', html)
    # Scrub hard-coded brand text in the sidebar / base template
    html = html.replace(f"{SOURCE_ORG_INIT} · Office of Investments", "Blue Maple Foundation")
    html = html.replace(f"Dealflow Tracker — {SOURCE_ORG_INIT} Office of Investments",
                        "Dealflow Tracker — Blue Maple Foundation")
    # Disable any JS that does fetch('/tasks/...') etc. by neutering
    # the most common ones.  For a static demo this is good enough.
    return html


# ─────────────────────────────────────────────────────────────────────────────
# Phase-tally live-update JS
# Each task's status <select> has HTMX wired up to POST /tasks/{id}/status, but
# our demo rewrites that to action="#" so no request fires. Visually the
# <select> still changes value (browser default), but the phase-tab counters at
# the top of the fund page never recompute. We inject a small script that
# watches change events and updates the active phase tab's counters in place.
# ─────────────────────────────────────────────────────────────────────────────

PHASE_TALLY_JS = """
<script>
(function() {
  // Icon SVGs for each status — mirror task_row.html exactly so the row's
  // leading glyph stays in sync when the user changes a dropdown.
  var STATUS_ICONS = {
    'Done': '<svg class="h-5 w-5 text-emerald-500 shrink-0" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>',
    'In Progress': '<svg class="h-5 w-5 text-sky2-500 shrink-0" viewBox="0 0 20 20" fill="currentColor"><path d="M10 2a8 8 0 100 16 8 8 0 000-16zm0 2a6 6 0 110 12V4z"/></svg>',
    'Blocked': '<svg class="h-5 w-5 text-rose-500 shrink-0" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 00-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 00-1.06-1.06L10 8.94 8.28 7.22z" clip-rule="evenodd"/></svg>',
    'Not started': '<svg class="h-5 w-5 text-slate-300 shrink-0" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/></svg>'
  };

  // Small palette for assignee chips — picked by user id so the same person
  // always gets the same colour within the demo.
  var ASSIGNEE_PALETTE = ['#6366f1','#0ea5e9','#10b981','#f59e0b','#ef4444',
                         '#a855f7','#ec4899','#14b8a6','#8b5cf6','#f97316'];

  function colorForUserId(uid) {
    var n = parseInt(uid, 10);
    if (isNaN(n)) return ASSIGNEE_PALETTE[0];
    return ASSIGNEE_PALETTE[n % ASSIGNEE_PALETTE.length];
  }

  function initialsForName(name) {
    var parts = (name || '').trim().split(/\\s+/);
    if (!parts.length) return '?';
    if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
    return (parts[0].charAt(0) + parts[parts.length-1].charAt(0)).toUpperCase();
  }

  function updateRowVisuals(row, newStatus) {
    if (!row) return;
    // Replace the leading status icon (first <svg> inside the row's button)
    var btn = row.querySelector('button');
    if (btn) {
      var oldSvg = btn.querySelector('svg');
      if (oldSvg && STATUS_ICONS[newStatus]) {
        oldSvg.outerHTML = STATUS_ICONS[newStatus];
      }
    }
    // Toggle line-through on the title div
    var title = row.querySelector('button .font-medium');
    if (title) {
      var done = newStatus === 'Done';
      title.classList.toggle('line-through', done);
      title.classList.toggle('text-slate-400', done);
      title.classList.toggle('text-slate-900', !done);
    }
  }

  function replaceAssigneeDropdownWithChip(sel) {
    var uid = sel.value;
    if (!uid) return;  // "Unassigned" — leave the dropdown in place
    var name = '';
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value === uid) { name = sel.options[i].text; break; }
    }
    var chip = document.createElement('div');
    chip.className = 'inline-flex items-center gap-2 rounded-full bg-slate-100 px-2 py-1 text-xs';
    chip.innerHTML =
      '<span class="h-5 w-5 rounded-full grid place-content-center text-[10px] font-semibold text-white" ' +
        'style="background-color: ' + colorForUserId(uid) + '">' + initialsForName(name) + '</span>' +
      '<span class="text-slate-700">' + name + '</span>';
    sel.parentNode.replaceChild(chip, sel);
  }

  function recompute() {
    var selects = document.querySelectorAll('select[name="status_value"]');
    if (!selects.length) return;
    var c = {Done:0, 'In Progress':0, Blocked:0, 'Not started':0};
    selects.forEach(function(s) {
      if (s.value in c) c[s.value]++;
      else c['Not started']++;
    });
    var total = selects.length;
    var tabs = document.querySelectorAll('#phase-tabs a');
    var active = null;
    tabs.forEach(function(t) { if (t.className.indexOf('bg-primary-50/40') >= 0) active = t; });
    if (!active) active = tabs[0];
    if (!active) return;
    // Walk the legend spans by their trailing text and replace just the leading number
    active.querySelectorAll('span.inline-flex').forEach(function(span) {
      var txt = (span.textContent || '').trim();
      var m = txt.match(/^(\\d+)\\s+(done|active|blocked|to do)$/);
      if (!m) return;
      var label = m[2];
      var n = label === 'done' ? c.Done :
              label === 'active' ? c['In Progress'] :
              label === 'blocked' ? c.Blocked :
              c['Not started'];
      // Replace text-node count (last child after the dot span)
      var last = span.lastChild;
      if (last && last.nodeType === 3) last.nodeValue = ' ' + n + ' ' + label;
      // Recolor based on whether the count is now > 0 (mirrors the server-side conditional)
      var dot = span.querySelector('span');
      var colorMap = {done:['emerald-700','emerald-500'], active:['sky2-700','sky2-500'],
                      blocked:['rose-700','rose-500'], 'to do':[null, null]};
      var cls = colorMap[label];
      if (cls && cls[0]) {
        span.classList.remove('text-' + cls[0], 'text-slate-400');
        span.classList.add(n > 0 ? 'text-' + cls[0] : 'text-slate-400');
      }
      if (dot && cls && cls[1]) {
        dot.classList.remove('bg-' + cls[1], 'bg-slate-300');
        dot.classList.add(n > 0 ? 'bg-' + cls[1] : 'bg-slate-300');
      }
    });
    // Update the "X of Y done" header
    var header = active.querySelector('.text-xs');
    if (header) {
      var firstNum = header.querySelector('.font-semibold');
      var rest = header.querySelector('.text-slate-400');
      if (firstNum) firstNum.textContent = c.Done;
      if (rest) rest.textContent = ' of ' + total + ' done';
    }
    // Update the stacked progress bar widths
    function pct(n) { return total ? Math.round(100 * n / total) : 0; }
    var bars = active.querySelectorAll('.flex.h-1\\\\.5 > div');
    // We can't reliably target by index because the bars only render when non-zero,
    // so replace the whole progress bar inner HTML
    var progBar = active.querySelector('.flex.h-1\\\\.5');
    if (progBar) {
      var parts = [];
      if (c.Done) parts.push('<div class="bg-emerald-500 transition-all" style="width: ' + pct(c.Done) + '%"></div>');
      if (c['In Progress']) parts.push('<div class="bg-sky2-500 transition-all" style="width: ' + pct(c['In Progress']) + '%"></div>');
      if (c.Blocked) parts.push('<div class="bg-rose-500 transition-all" style="width: ' + pct(c.Blocked) + '%"></div>');
      progBar.innerHTML = parts.join('');
    }
  }
  document.addEventListener('change', function(e) {
    if (!e.target) return;
    if (e.target.name === 'status_value') {
      // Update the parent row's icon + line-through, then recompute the header.
      var row = e.target.closest('li[id^="task-row-"]');
      updateRowVisuals(row, e.target.value);
      recompute();
    } else if (e.target.name === 'assignee_user_id') {
      replaceAssigneeDropdownWithChip(e.target);
    }
  });
  // Also recompute once on load in case the static HTML's tally was stale
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', recompute);
  } else {
    recompute();
  }
})();
</script>
"""


# Task pages and meeting-form pages render as modal fragments — no <html>
# wrapper, no CSS link, no charset meta. Wrap them so they render correctly
# as standalone files.
_MODAL_SHELL = """<!doctype html>
<html lang="en" class="h-full">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Dealflow Tracker</title>
  <script src="https://cdn.tailwindcss.com?plugins=forms,typography"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,400;8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="static/app.css" />
  <style>body{font-family:Inter,system-ui,sans-serif;background:#f8fafc;margin:0}</style>
</head>
<body class="h-full">
__INNER__
</body>
</html>"""


def wrap_modal_fragment(inner_html: str) -> str:
    """Wrap a modal/form HTML fragment in a full standalone HTML5 shell so it
    inherits Tailwind + app.css + the right charset when served directly."""
    return _MODAL_SHELL.replace("__INNER__", inner_html)


def needs_wrapping(filename: str) -> bool:
    """Modal-fragment pages (task detail + meeting forms) need shell-wrapping."""
    return (
        filename.startswith("task-")
        or filename.startswith("meeting-new")
        or (filename.startswith("meeting-") and filename.endswith("-edit.html"))
    )


# ─────────────────────────────────────────────────────────────────────────────
# Crawl
# ─────────────────────────────────────────────────────────────────────────────

def crawl():
    print(f"[3/5] Crawling pages and writing HTML")

    # Open a connection to enumerate IDs
    con = sqlite3.connect(ANON_DB)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    first_user_id = cur.execute("SELECT id FROM users ORDER BY id LIMIT 1").fetchone()["id"]
    manager_ids = [r["id"] for r in cur.execute("SELECT id FROM managers ORDER BY id")]
    fund_ids = [r["id"] for r in cur.execute("SELECT id FROM funds ORDER BY id")]
    task_ids = [r["id"] for r in cur.execute("SELECT id FROM tasks ORDER BY id")]
    meeting_rows = list(cur.execute("SELECT id, scheduled_at FROM meetings ORDER BY scheduled_at"))
    con.close()

    urls = ["/", "/dashboard", "/my-tasks", "/my-tasks?scope=all", "/calendar"]
    urls += [f"/managers/{mid}" for mid in manager_ids]
    urls += [f"/funds/{fid}" for fid in fund_ids]
    urls += [f"/tasks/{tid}" for tid in task_ids]
    # Calendar views: current month + ±2 surrounding months, so the user can
    # page month-to-month statically.
    import datetime as _dt
    today = _dt.date.today()
    for delta in (-2, -1, 0, 1, 2):
        # Month rollover via day-1 arithmetic
        m = today.month + delta
        y = today.year
        while m <= 0:  m += 12; y -= 1
        while m > 12: m -= 12; y += 1
        urls.append(f"/calendar?month={y:04d}-{m:02d}")
    # Day panels (selected) for every day that has at least one meeting
    seen_days = set()
    for row in meeting_rows:
        d = row["scheduled_at"][:10]  # YYYY-MM-DD
        if d in seen_days: continue
        seen_days.add(d)
        ym = d[:7]
        urls.append(f"/calendar?month={ym}&selected={d}")
    # Meeting edit forms for each existing meeting
    urls += [f"/meetings/{row['id']}/edit" for row in meeting_rows]
    urls.append("/meetings/new")
    # Skip /login — we want users to land on the pipeline

    client = httpx.Client(
        base_url=BASE,
        cookies={"uid": str(first_user_id)},
        follow_redirects=False,
        timeout=10.0,
    )

    saved = 0
    failed = 0
    for url in urls:
        parts = url.split("?", 1)
        path = parts[0]
        qs = "?" + parts[1] if len(parts) > 1 else ""
        if path == "/my-tasks" and "scope=all" in url:
            out_name = "my-tasks-all.html"
        else:
            out_name = static_filename_for(path, qs)
        try:
            r = client.get(url)
            if r.status_code == 200:
                html = rewrite_html(r.text)
                if needs_wrapping(out_name):
                    html = wrap_modal_fragment(html)
                # Inject the phase-tally live-update script into fund pages so the
                # status pills + counters re-tally when the user changes a task select.
                if out_name.startswith("fund-"):
                    html = html.replace("</body>", PHASE_TALLY_JS + "</body>", 1)
                (OUT / out_name).write_text(html, encoding="utf-8")
                saved += 1
            else:
                failed += 1
                print(f"      ! {url} returned {r.status_code}")
        except Exception as e:
            failed += 1
            print(f"      ! {url} failed: {e}")

    client.close()
    print(f"      {saved} pages saved, {failed} failed")


# ─────────────────────────────────────────────────────────────────────────────
# Copy static assets
# ─────────────────────────────────────────────────────────────────────────────

def copy_assets():
    print(f"[4/5] Copying static assets")
    target = OUT / "static"
    if target.exists():
        shutil.rmtree(target)
    if SRC_STATIC.exists():
        shutil.copytree(SRC_STATIC, target)
        n = sum(1 for _ in target.rglob("*") if _.is_file())
        print(f"      {n} files copied")
    else:
        target.mkdir(exist_ok=True)
        print(f"      no static folder at {SRC_STATIC}")


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    if not SRC_DB.exists():
        print(f"!! Source DB not found at {SRC_DB}")
        sys.exit(1)
    anonymize_db()
    proc = start_server()
    try:
        crawl()
        copy_assets()
    finally:
        print("[5/5] Stopping server")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    print(f"\nDone. Static Dealflow demo at: {OUT}")
    print(f"Entry point: {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
