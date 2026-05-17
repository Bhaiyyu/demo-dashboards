"""
take_screenshots.py
Captures a walkthrough screenshot series for all four demo dashboards
using Playwright. Requires the dev server to be running on port 8765.

Run:
    python take_screenshots.py
"""

import io
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = Path(__file__).parent
SHOTS = HERE / "screenshots"
SHOTS.mkdir(exist_ok=True)

BASE = "http://localhost:8765"
VIEWPORT = {"width": 1500, "height": 900}


def shot(page, name, **kwargs):
    """Take a screenshot and save it."""
    path = SHOTS / name
    page.screenshot(path=str(path), **kwargs)
    print(f"  -> {name}")
    return path


def wait_idle(page, ms=500):
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(ms)


def cap_performance(page):
    print("\n[1/4] Performance Report")
    page.goto(f"{BASE}/performance.html")
    wait_idle(page, 1500)

    # Helper: click the first manager row.
    # MGR_INDEX is declared with `let` so it isn't reachable from page.evaluate.
    # Use a structural-labels deny-list + benchmark filter instead.
    click_mgr = """() => {
      const STRUCTURAL = new Set([
        'Public Equity','Hedged Strategies','Credit & Fixed Income','Fixed Income',
        'Private Investments','Private Assets','Liquidating','Liquidating Managers',
        'LTP Total (100% of NAV)','LTP-ex-privates (~76%)','Total LTP','Cash',
        'U.S. Equity','Global Equity','EM Equity','International Equity',
        'Buyout','Growth','Growth Equity','Opportunistic','Real Assets','Venture',
        'US Equity','Private','Cash in Transit','Public Assets',
        'Portfolio Performance Summary','Portfolio Total','Portfolio Performance Report'
      ]);
      const rows = document.querySelectorAll('main table tbody tr');
      for (const r of rows) {
        const cell = r.querySelector('td');
        if (!cell) continue;
        let name = (cell.textContent || '').trim()
          .replace(/^[\\u25B8\\u25BE\\u25BA\\u25B4\\u25B9\\u25BF]+\\s*/, '');
        if (!name || STRUCTURAL.has(name)) continue;
        if (/^(Portfolio|Total |Portfolio Total)/.test(name)) continue;
        if (/MSCI|Russell|Bloomberg|HFRI|S&P|Cambridge|Burgiss/i.test(name)) continue;
        r.scrollIntoView({block: 'center'});
        r.click();
        // Give the detail panel a beat to populate before resolving
        return name;
      }
      return null;
    }"""

    # 1. Hero / Summary section
    shot(page, "perf-01-hero.png")

    # 2. Sidebar nav — wider crop so it renders at natural size, not stretched
    shot(page, "perf-02-sidebar.png", clip={"x": 0, "y": 90, "width": 240, "height": 380})

    # 3. Navigate to Absolute % Returns (where managers live), then click one
    page.evaluate("""() => {
      for (const i of document.querySelectorAll('.nav-item')) {
        if (/Absolute %/.test(i.textContent)) { i.click(); return; }
      }
    }""")
    page.wait_for_timeout(700)
    mgr_clicked = page.evaluate(click_mgr)
    page.wait_for_timeout(900)
    print(f"  (manager clicked: {mgr_clicked})")

    # Move scroll back to the top so screenshot framing is consistent
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)

    shot(page, "perf-05-abs-returns.png")
    # 5 = full Abs % Returns view with detail panel populated
    shot(page, "perf-03-manager-detail.png")

    # 4. Detail panel close-up
    shot(page, "perf-04-detail-panel.png", clip={"x": 1080, "y": 110, "width": 420, "height": 780})

    # 6. Absolute $ PnL section
    page.evaluate("""() => {
      for (const i of document.querySelectorAll('.nav-item')) {
        if (/\\$ PnL|Dollar/.test(i.textContent)) { i.click(); return; }
      }
    }""")
    page.wait_for_timeout(500)
    shot(page, "perf-06-abs-pnl.png")

    # 7. Valuation Bridges — click a row that has bridge data (private fund)
    page.evaluate("""() => {
      for (const i of document.querySelectorAll('.nav-item')) {
        if (/Valuation Bridge/.test(i.textContent)) { i.click(); return; }
      }
    }""")
    page.wait_for_timeout(700)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(200)
    shot(page, "perf-07-valuation-bridges.png")

    # 8. Click any manager row on the Valuation Bridges screen — every row here has bridge data
    mgr2 = page.evaluate(click_mgr)
    page.wait_for_timeout(900)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    print(f"  (bridges manager clicked: {mgr2})")
    # Capture the detail panel crop (now with waterfall populated)
    shot(page, "perf-08-waterfall.png", clip={"x": 1080, "y": 110, "width": 420, "height": 780})

    # 9. Trends
    page.evaluate("""() => {
      const items = document.querySelectorAll('.nav-item');
      for (const i of items) if (/Trends/.test(i.textContent)) { i.click(); break; }
    }""")
    page.wait_for_timeout(500)
    shot(page, "perf-09-trends.png")

    # 10. Snapshot month picker - open the dropdown
    page.evaluate("""() => {
      const sel = document.getElementById('snap-month');
      if (sel && sel.options.length > 1) {
        sel.selectedIndex = Math.max(0, sel.options.length - 2);
        sel.dispatchEvent(new Event('change'));
      }
    }""")
    page.wait_for_timeout(500)
    shot(page, "perf-10-snapshot-picker.png", clip={"x": 280, "y": 0, "width": 1200, "height": 110})


def cap_signoffs(page):
    print("\n[2/4] Recon Sign-offs")
    page.goto(f"{BASE}/signoffs.html")
    wait_idle(page, 1200)

    # 1. Hero - main view
    shot(page, "sign-01-hero.png")

    # 2. Asset class hierarchy view
    shot(page, "sign-02-table.png", clip={"x": 0, "y": 80, "width": 1500, "height": 700})

    # 3. Click a manager leaf to open the detail panel with sign-off form
    page.evaluate("""() => {
      const rows = document.querySelectorAll('tbody tr');
      for (const r of rows) {
        if (r.dataset.kind === 'leaf' || r.querySelector('td:not(.ac-row)')) {
          r.click();
          break;
        }
      }
      // fallback - just click any manager-looking row
      const ar = document.querySelectorAll('tbody tr');
      for (const r of ar) {
        const txt = r.textContent || '';
        if (txt.match(/Capital|Partners|Equity|Ventures/)) {
          r.click(); return;
        }
      }
    }""")
    page.wait_for_timeout(800)
    shot(page, "sign-03-detail-panel.png")

    # 4. Open the threshold details
    page.evaluate("""() => {
      const det = document.querySelector('details.thresholds');
      if (det) det.open = true;
    }""")
    page.wait_for_timeout(400)
    shot(page, "sign-04-thresholds.png")

    # Close it
    page.evaluate("""() => {
      const det = document.querySelector('details.thresholds');
      if (det) det.open = false;
    }""")
    page.wait_for_timeout(200)

    # 5. Apply a filter - select "Only unresolved"
    page.evaluate("""() => {
      const sel = document.getElementById('filterSel');
      if (sel) {
        for (const o of sel.options) {
          if (/unresolved/i.test(o.textContent)) { sel.value = o.value; break; }
        }
        sel.dispatchEvent(new Event('change'));
      }
    }""")
    page.wait_for_timeout(500)
    shot(page, "sign-05-filter-unresolved.png")

    # Reset filter
    page.evaluate("""() => {
      const sel = document.getElementById('filterSel');
      if (sel) {
        sel.value = sel.options[0].value;
        sel.dispatchEvent(new Event('change'));
      }
    }""")
    page.wait_for_timeout(300)

    # 6. Try a search
    page.evaluate("""() => {
      const inp = document.getElementById('searchBox');
      if (inp) {
        inp.value = 'Capital';
        inp.dispatchEvent(new Event('input'));
      }
    }""")
    page.wait_for_timeout(500)
    shot(page, "sign-06-search.png")

    # Clear search
    page.evaluate("""() => {
      const inp = document.getElementById('searchBox');
      if (inp) { inp.value = ''; inp.dispatchEvent(new Event('input')); }
    }""")
    page.wait_for_timeout(300)

    # 7. Save / shared drive button area (top-right of toolbar)
    shot(page, "sign-07-toolbar.png", clip={"x": 0, "y": 80, "width": 1500, "height": 60})

    # 8. A signed-off row (find a signedOff:true entry and click it)
    page.evaluate("""() => {
      const keys = Object.keys(SHARED_SIGNOFFS || {});
      for (const k of keys) {
        if (SHARED_SIGNOFFS[k].signedOff) {
          // find the row whose label matches the third part of the key
          const mgr = k.split('||')[2];
          const rows = document.querySelectorAll('tbody tr');
          for (const r of rows) {
            if (r.textContent && r.textContent.indexOf(mgr) !== -1) {
              r.click(); return;
            }
          }
        }
      }
    }""")
    page.wait_for_timeout(700)
    shot(page, "sign-08-signed-row.png")


def cap_private(page):
    print("\n[3/4] Private Recon")
    page.goto(f"{BASE}/private-recon.html")
    wait_idle(page, 1200)

    # 1. Hero / default view
    shot(page, "priv-01-hero.png")

    # 2. Scatter plot close-up
    shot(page, "priv-02-scatter.png", clip={"x": 0, "y": 200, "width": 1500, "height": 400})

    # 3. Change scatter metric to TVPI
    page.select_option("#sc-metric", "tvpi")
    page.wait_for_timeout(500)
    shot(page, "priv-03-scatter-tvpi.png", clip={"x": 0, "y": 200, "width": 1500, "height": 400})

    # 4. Change scatter to MSCI vs PCAP
    page.select_option("#sc-y", "pcap")
    page.select_option("#sc-metric", "nav")
    page.wait_for_timeout(500)
    shot(page, "priv-04-scatter-pcap.png", clip={"x": 0, "y": 200, "width": 1500, "height": 400})

    # 5. Reset scatter and show a region of the table with densely-populated MSCI / Backstop / PCAP rows.
    # The first ~15 rows (alphabetical Buyout funds) tend to have sparse Backstop coverage,
    # so we scroll into the body of the table to find a section with all three sources populated.
    page.select_option("#sc-y", "bs")
    page.wait_for_timeout(300)
    # Find the first tbody row that has non-empty MSCI, Backstop, AND PCAP NAV cells, then scroll to it
    page.evaluate("""() => {
      const rows = document.querySelectorAll('tbody tr');
      for (const r of rows) {
        const msci = r.querySelector('[data-col="msci_nav"]')?.textContent || '';
        const bs   = r.querySelector('[data-col="bs_nav"]')?.textContent || '';
        const pcap = r.querySelector('[data-col="pcap_nav"]')?.textContent || '';
        const isMissing = s => !s.trim() || s.includes('—');
        if (!isMissing(msci) && !isMissing(bs) && !isMissing(pcap)) {
          r.scrollIntoView({block: 'start', behavior: 'instant'});
          window.scrollBy(0, -120);  // leave a bit of header context above
          return r.querySelector('td')?.textContent || '';
        }
      }
      return null;
    }""")
    page.wait_for_timeout(500)
    # Capture the table viewport area (where we just scrolled the dense rows into view)
    shot(page, "priv-05-table.png", clip={"x": 0, "y": 140, "width": 1500, "height": 320})
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(200)

    # 6. Open column picker
    page.evaluate("""() => {
      const d = document.querySelector('.col-picker');
      if (d) d.open = true;
    }""")
    page.wait_for_timeout(400)
    shot(page, "priv-06-column-picker.png")

    # Close picker
    page.evaluate("""() => {
      const d = document.querySelector('.col-picker');
      if (d) d.open = false;
    }""")
    page.wait_for_timeout(200)

    # 7. Period selector & filter
    shot(page, "priv-07-toolbar.png", clip={"x": 0, "y": 80, "width": 1500, "height": 60})

    # 8. Filter to one asset class
    cls_opts = page.evaluate("""() => {
      const sel = document.getElementById('cls');
      return [...sel.options].map(o => o.value).filter(v => v);
    }""")
    if cls_opts:
        page.select_option("#cls", cls_opts[0])
        page.wait_for_timeout(500)
        shot(page, "priv-08-filtered.png")
        page.select_option("#cls", "")
        page.wait_for_timeout(300)

    # 9. Cards / summary stats close-up
    shot(page, "priv-09-cards.png", clip={"x": 0, "y": 140, "width": 1500, "height": 80})


def cap_public(page):
    print("\n[4/4] Public Recon")
    page.goto(f"{BASE}/public-recon.html")
    wait_idle(page, 1200)

    # 1. Hero
    shot(page, "pub-01-hero.png")

    # 2. Scatter plot for MV
    shot(page, "pub-02-scatter-mv.png", clip={"x": 0, "y": 200, "width": 1500, "height": 400})

    # 3. Scatter for returns (FYTD %)
    page.select_option("#sc-metric", "ret_fytd")
    page.wait_for_timeout(500)
    shot(page, "pub-03-scatter-returns.png", clip={"x": 0, "y": 200, "width": 1500, "height": 400})

    # 4. Reset metric and show table with group headers
    page.select_option("#sc-metric", "market_value")
    page.wait_for_timeout(300)
    shot(page, "pub-04-table-groups.png", clip={"x": 0, "y": 620, "width": 1500, "height": 280})

    # 5. Open column picker showing 38 options
    page.evaluate("""() => {
      const d = document.querySelector('.col-picker');
      if (d) d.open = true;
    }""")
    page.wait_for_timeout(400)
    shot(page, "pub-05-column-picker.png")

    # 6. Show all columns (huge table)
    page.evaluate("""() => {
      const btn = document.querySelector('[data-act="show-all"]');
      if (btn) btn.click();
    }""")
    page.wait_for_timeout(500)
    shot(page, "pub-06-all-columns.png")

    # Reset
    page.evaluate("""() => {
      const btn = document.querySelector('[data-act="reset"]');
      if (btn) btn.click();
      const d = document.querySelector('.col-picker');
      if (d) d.open = false;
    }""")
    page.wait_for_timeout(400)

    # 7. Filter by asset class
    cls_opts = page.evaluate("""() => {
      const sel = document.getElementById('cls');
      return [...sel.options].map(o => o.value).filter(v => v);
    }""")
    if cls_opts:
        page.select_option("#cls", cls_opts[0])
        page.wait_for_timeout(500)
        shot(page, "pub-07-filtered.png")
        page.select_option("#cls", "")
        page.wait_for_timeout(300)

    # 8. Scatter X=Backstop Y=PCAP (showing 3-way recon)
    page.select_option("#sc-x", "bs")
    page.select_option("#sc-y", "pcap")
    page.wait_for_timeout(500)
    shot(page, "pub-08-scatter-3way.png", clip={"x": 0, "y": 200, "width": 1500, "height": 400})


def cap_landing(page):
    print("\n[0/6] Landing page")
    page.goto(f"{BASE}/")
    wait_idle(page, 800)
    shot(page, "landing-hero.png")


def cap_dealflow(page):
    print("\n[5/6] Dealflow Tracker")
    page.goto(f"{BASE}/dealflow/index.html")
    wait_idle(page, 1200)

    # 1. Hero / pipeline view
    shot(page, "deal-01-hero.png")

    # 2. Pipeline filtered view (apply status filter)
    page.evaluate("""() => {
      const sel = document.querySelector('select[name="status_filter"]');
      if (sel) {
        for (const o of sel.options) {
          if (/Active diligence|Diligence/i.test(o.textContent)) { sel.value = o.value; sel.form?.submit(); break; }
        }
      }
    }""")
    page.wait_for_timeout(800)

    # 3. Dashboard
    page.goto(f"{BASE}/dealflow/dashboard.html")
    wait_idle(page, 800)
    shot(page, "deal-02-dashboard.png")

    # 4. My tasks
    page.goto(f"{BASE}/dealflow/my-tasks.html")
    wait_idle(page, 800)
    shot(page, "deal-03-my-tasks.png")

    # 5. Manager workspace — find a manager with a fund
    page.goto(f"{BASE}/dealflow/index.html")
    wait_idle(page, 600)
    href = page.evaluate("""() => {
      const a = document.querySelector('table tbody tr a[href^="manager-"]');
      return a ? a.getAttribute('href') : null;
    }""")
    if href:
        page.goto(f"{BASE}/dealflow/{href}")
        wait_idle(page, 800)
        shot(page, "deal-04-manager.png")
        # Click into a fund from the manager page
        fund_href = page.evaluate("""() => {
          const a = document.querySelector('a[href^="fund-"]');
          return a ? a.getAttribute('href') : null;
        }""")
        if fund_href:
            page.goto(f"{BASE}/dealflow/{fund_href}")
            wait_idle(page, 800)
            shot(page, "deal-05-fund.png")
            # 6. Phase / task detail close-up (clip the task lane area)
            shot(page, "deal-06-tasks.png", clip={"x": 280, "y": 280, "width": 1200, "height": 600})
            # 7. Find a task on the fund page. Task rows are <button hx-get="/tasks/N">
            # (HTMX, not <a href>), so derive the static task filename ourselves.
            task_href = page.evaluate("""() => {
              const a = document.querySelector('a[href^="task-"]');
              if (a) return a.getAttribute('href');
              const btn = document.querySelector('button[hx-get^="/tasks/"]');
              if (btn) {
                const m = btn.getAttribute('hx-get').match(/\\/tasks\\/(\\d+)/);
                if (m) return 'task-' + m[1] + '.html';
              }
              return null;
            }""")
            if task_href:
                # The static task page is a bare modal with no host page behind it,
                # so the screenshot looks like a card floating on grey. Composite
                # it onto the still-loaded fund Kanban page to match what users
                # see live (HTMX swaps the modal into #modal-container in-page).
                task_file = HERE / "dealflow" / task_href
                task_html = task_file.read_text(encoding="utf-8")
                # Pull out just the <body> contents (the modal wrapper div).
                body_start = task_html.find("<body")
                body_open_end = task_html.find(">", body_start) + 1
                body_end = task_html.find("</body>")
                modal_html = task_html[body_open_end:body_end]
                page.evaluate(
                    """(html) => {
                      // Scroll the fund page so the Kanban lanes (not the
                      // fund-metadata sidebar) are what shows around the modal.
                      const lanes = document.querySelector('[id^="phase-tabs"], .phase-tabs');
                      if (lanes) lanes.scrollIntoView({block: 'start'});
                      // Keep the modal's built-in dark backdrop — most realistic;
                      // the backdrop-blur on the Kanban behind hints at depth
                      // without making the modal look like it floats in a void.
                      const parser = new DOMParser();
                      const doc = parser.parseFromString(html, 'text/html');
                      const overlay = doc.body.firstElementChild;
                      if (overlay) document.body.appendChild(overlay);
                    }""",
                    modal_html,
                )
                page.wait_for_timeout(500)
                shot(page, "deal-07-task.png")

    # 8. Sidebar nav close-up
    page.goto(f"{BASE}/dealflow/index.html")
    wait_idle(page, 500)
    shot(page, "deal-08-sidebar.png", clip={"x": 0, "y": 0, "width": 260, "height": 700})

    # 9. Calendar — find the calendar landing page (current month)
    cal_href = page.evaluate("""() => {
      const a = document.querySelector('a[href^="calendar"]');
      return a ? a.getAttribute('href') : null;
    }""")
    if cal_href:
        page.goto(f"{BASE}/dealflow/{cal_href}")
        wait_idle(page, 700)
        shot(page, "deal-09-calendar.png")
        # 10. Day panel — pick a day-selected calendar file from disk. The
        # rewriter bakes day URLs as calendar-YYYY-MM-dYYYY-MM-DD.html.
        day_files = sorted((HERE / "dealflow").glob("calendar-*-d*.html"))
        if day_files:
            page.goto(f"{BASE}/dealflow/{day_files[len(day_files)//2].name}")
            wait_idle(page, 700)
            shot(page, "deal-10-day-panel.png")
        # 11. Meeting edit form — pick the first meeting-N-edit.html on disk.
        edit_files = sorted((HERE / "dealflow").glob("meeting-*-edit.html"))
        if edit_files:
            page.goto(f"{BASE}/dealflow/{edit_files[0].name}")
            wait_idle(page, 600)
            shot(page, "deal-11-meeting-edit.png")
        # 12. New meeting form
        page.goto(f"{BASE}/dealflow/meeting-new.html")
        wait_idle(page, 500)
        shot(page, "deal-12-meeting-new.png")

    # 13. Status update widget close-up — manager page, status dropdown area.
    # Navigate back to the pipeline first (current page may be meeting-new).
    page.goto(f"{BASE}/dealflow/index.html")
    wait_idle(page, 400)
    href = page.evaluate("""() => {
      const a = document.querySelector('table tbody tr a[href^="manager-"]');
      return a ? a.getAttribute('href') : null;
    }""")
    if href:
        page.goto(f"{BASE}/dealflow/{href}")
        wait_idle(page, 600)
        # The status form is typically near the top of the manager page
        shot(page, "deal-13-status-update.png", clip={"x": 240, "y": 80, "width": 1200, "height": 360})


def cap_canoe(page):
    print("\n[6/6] Canoe Documents")
    page.goto(f"{BASE}/canoe/index.html")
    # Demo shim bypasses the auth gate and boots; give it time to load data and
    # render the Chart.js donut before screenshotting.
    wait_idle(page, 3000)
    page.wait_for_selector("#asset-chart", timeout=5000)
    page.wait_for_timeout(1500)

    # 1. Hero — top of page
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    shot(page, "canoe-01-hero.png")

    # 2 (referenced as canoe-06-charts in the guide): donut + quick chips area.
    # The header is sticky (~111px). Scroll so the NL bar (pageTop=1056) and
    # donut card (pageTop=1077) sit below the header.
    page.evaluate("window.scrollTo(0, 936)")
    page.wait_for_timeout(500)
    shot(page, "canoe-06-charts.png")

    # 3 (canoe-05-nl-query): type the query, click Parse, wait for filters to
    # auto-populate, then screenshot.
    page.evaluate("""() => {
      const inp = document.querySelector('#nl-query');
      if (inp) {
        inp.focus();
        inp.value = 'capital calls from 2025';
        inp.dispatchEvent(new Event('input', {bubbles: true}));
      }
    }""")
    page.wait_for_timeout(300)
    page.evaluate("""() => {
      const btn = document.querySelector('#nl-parse');
      if (btn) btn.click();
    }""")
    # Claude-mocked parse + filter population takes ~1-2s in the demo shim.
    page.wait_for_timeout(2200)
    # Force-open the structured filter so the populated fields are visible.
    page.evaluate("""() => {
      const tree = document.getElementById('asset-tree-card');
      if (tree) tree.open = false;
      const filt = document.getElementById('f-asset-class')?.closest('details');
      if (filt) filt.open = true;
    }""")
    page.evaluate("window.scrollTo(0, 936)")
    page.wait_for_timeout(500)
    shot(page, "canoe-05-nl-query.png")

    # 4 (canoe-02-filters): structured filter card. Force-open the <details>
    # and collapse the tree above it so the filter panel is the dominant
    # element in the shot.
    page.evaluate("""() => {
      const tree = document.getElementById('asset-tree-card');
      if (tree) tree.open = false;
      const filt = document.getElementById('f-asset-class')?.closest('details');
      if (filt) {
        filt.open = true;
        const r = filt.getBoundingClientRect();
        window.scrollBy(0, r.top - 130);
      }
    }""")
    page.wait_for_timeout(500)
    shot(page, "canoe-02-filters.png")

    # 5 (canoe-04-asset-tree): the asset-class tree (Asset → Sub-class → Fund)
    # is injected by canoe-demo-shim.js. Expand the first two asset classes
    # plus a sub-class so the screenshot shows real hierarchy.
    page.evaluate("""() => {
      const card = document.getElementById('asset-tree-card');
      if (!card) return;
      card.open = true;  // canoe-02 step may have collapsed it
      // Open the first two asset-class branches plus their first sub-class.
      const acDetails = card.querySelectorAll(':scope > ul > li > details');
      for (let i = 0; i < Math.min(2, acDetails.length); i++) {
        acDetails[i].open = true;
        const subDetails = acDetails[i].querySelectorAll(':scope > ul > li > details');
        if (subDetails.length) subDetails[0].open = true;
      }
    }""")
    page.wait_for_timeout(300)
    # Scroll so the tree card sits below the sticky header
    page.evaluate("""() => {
      const card = document.getElementById('asset-tree-card');
      if (card) {
        const r = card.getBoundingClientRect();
        window.scrollBy(0, r.top - 130);
      }
    }""")
    page.wait_for_timeout(400)
    shot(page, "canoe-04-asset-tree.png")

    # 6 (canoe-03-search-results): scroll results title below the sticky header.
    page.evaluate("""() => {
      const el = document.querySelector('#results-title');
      if (el) {
        const r = el.getBoundingClientRect();
        window.scrollBy(0, r.top - 130);
      }
    }""")
    page.wait_for_timeout(400)
    shot(page, "canoe-03-search-results.png")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport=VIEWPORT, device_scale_factor=1.5)
        page = context.new_page()
        try:
            cap_landing(page)
            cap_performance(page)
            cap_signoffs(page)
            cap_private(page)
            cap_public(page)
            cap_dealflow(page)
            cap_canoe(page)
        finally:
            browser.close()
    print(f"\nDone. {sum(1 for _ in SHOTS.glob('*.png'))} screenshots in {SHOTS}")


if __name__ == "__main__":
    main()
