"""
build_guides.py
Generates the rich landing page (index.html) and six dashboard guide pages:
  performance-guide.html, signoffs-guide.html, private-recon-guide.html,
  public-recon-guide.html, dealflow-guide.html, canoe-guide.html

Each guide page has: Why / Data / Features / How to use sections with screenshots.

Run after build_demos.py + take_screenshots.py:
    python build_guides.py
"""

from pathlib import Path

HERE = Path(__file__).parent
SHOTS = "screenshots"

BRAND = "Blue Maple Foundation"
TAGLINE = "Investment Analytics Demos"

MAPLE_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -52 100 104" aria-label="Blue Maple Foundation">
  <g>
    <rect x="-1.2" y="36" width="2.4" height="14" rx="1" fill="#1e3a8a"/>
    <path fill="#2563eb" stroke="#1e3a8a" stroke-width="1" stroke-linejoin="round"
          d="M0,-46
             L7,-26 L24,-30 L17,-13 L33,-6 L19,3 L37,12 L23,18 L28,36 L9,28 L0,42 L-9,28 L-28,36 L-23,18 L-37,12 L-19,3 L-33,-6 L-17,-13 L-24,-30 L-7,-26 Z"/>
  </g>
</svg>'''

# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Shared CSS
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

SHARED_CSS = """
  :root{
    --bg:#f7f8fa; --card:#fff; --border:#e3e6ec; --text:#1f2937; --muted:#6b7280;
    --blue:#1d4ed8; --blue-dk:#1e3a8a; --blue-lt:#dbeafe; --blue-50:#eff6ff;
    --accent:#0b1e54;
    --ok:#16a34a; --warn:#d97706; --alert:#dc2626;
    --row-hover:#f1f5f9;
  }
  *,*::before,*::after{box-sizing:border-box}
  html,body{margin:0;padding:0;background:var(--bg);color:var(--text);
    font-family:-apple-system,'Inter',Segoe UI,Roboto,sans-serif;
    font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
  a{color:var(--blue);text-decoration:none}
  a:hover{text-decoration:underline}
  .top-nav{
    position:sticky;top:0;z-index:50;background:rgba(255,255,255,.95);
    backdrop-filter:blur(8px);border-bottom:1px solid var(--border);
    padding:10px 22px;display:flex;align-items:center;gap:14px
  }
  .top-nav .logo{height:32px;width:32px;display:inline-flex}
  .top-nav .logo svg{height:100%;width:100%}
  .top-nav .brand-name{font-size:14px;font-weight:700;color:var(--blue-dk);
    letter-spacing:.04em}
  .top-nav .spacer{flex:1}
  .top-nav a{font-size:13px;color:var(--text);font-weight:500}
  .top-nav a.cta{background:var(--blue);color:#fff;padding:6px 14px;border-radius:6px;font-weight:600}
  .top-nav a.cta:hover{background:var(--blue-dk);text-decoration:none}

  .hero{background:linear-gradient(135deg,#0b1e54 0%, #1d4ed8 70%, #3b82f6 100%);
    color:#fff;padding:64px 22px 56px;position:relative;overflow:hidden}
  .hero::before{content:'';position:absolute;inset:0;
    background-image:radial-gradient(circle at 15% 30%, rgba(255,255,255,.08), transparent 40%),
    radial-gradient(circle at 85% 70%, rgba(255,255,255,.05), transparent 40%);}
  .hero-inner{max-width:1100px;margin:0 auto;position:relative;z-index:1}
  .hero .eyebrow{font-size:12px;font-weight:700;color:#bfdbfe;
    letter-spacing:.18em;text-transform:uppercase;margin-bottom:14px}
  .hero h1{font-size:42px;font-weight:800;margin:0 0 14px;line-height:1.15;letter-spacing:-.01em}
  .hero h2{font-size:32px;font-weight:800;margin:0 0 14px;line-height:1.2}
  .hero .lede{font-size:18px;color:rgba(255,255,255,.85);max-width:720px;margin:0;line-height:1.55}
  .hero .stats{display:flex;gap:36px;margin-top:30px;flex-wrap:wrap}
  .hero .stats .stat .n{font-size:30px;font-weight:800;color:#fff}
  .hero .stats .stat .l{font-size:11px;color:#bfdbfe;text-transform:uppercase;
    letter-spacing:.1em;margin-top:2px;font-weight:600}
  .hero .actions{margin-top:32px;display:flex;gap:12px;flex-wrap:wrap}
  .hero .actions a{padding:12px 22px;border-radius:8px;font-weight:600;font-size:15px;
    display:inline-flex;align-items:center;gap:8px}
  .hero .actions .primary{background:#fff;color:var(--blue-dk)}
  .hero .actions .primary:hover{background:#bfdbfe;text-decoration:none}
  .hero .actions .secondary{background:rgba(255,255,255,.12);color:#fff;
    border:1px solid rgba(255,255,255,.3)}
  .hero .actions .secondary:hover{background:rgba(255,255,255,.2);text-decoration:none}

  main{max-width:1100px;margin:0 auto;padding:48px 22px}
  section{margin-bottom:56px}
  section h2{font-size:26px;font-weight:800;margin:0 0 6px;color:var(--blue-dk);
    letter-spacing:-.01em}
  section h2 .num{display:inline-block;font-size:12px;font-weight:700;color:var(--blue);
    background:var(--blue-lt);padding:2px 8px;border-radius:10px;
    margin-right:10px;vertical-align:middle;letter-spacing:.05em}
  section h3{font-size:18px;font-weight:700;margin:24px 0 8px;color:var(--text)}
  section .sub{color:var(--muted);font-size:14px;margin:0 0 24px}
  section p{margin:0 0 14px}
  section ul{margin:0 0 14px;padding-left:22px}
  section li{margin:6px 0}
  section li strong{color:var(--blue-dk)}
  .pill{display:inline-block;font-size:11px;font-weight:600;padding:2px 8px;
    border-radius:10px;background:var(--blue-50);color:var(--blue-dk);
    letter-spacing:.04em;margin:0 4px 4px 0}
  .pill.warn{background:#fef3c7;color:#92400e}
  .pill.ok{background:#dcfce7;color:#166534}
  .pill.bad{background:#fee2e2;color:#991b1b}
  code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;
    background:#f3f4f6;padding:1px 5px;border-radius:3px;font-size:.92em}

  .card-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));
    gap:18px;margin:24px 0}
  .feat-card{background:var(--card);border:1px solid var(--border);
    border-radius:10px;padding:18px}
  .feat-card .icon{font-size:22px;margin-bottom:8px}
  .feat-card h4{margin:0 0 6px;font-size:15px;color:var(--blue-dk)}
  .feat-card p{font-size:13px;color:var(--muted);margin:0;line-height:1.5}

  .step{display:flex;gap:18px;align-items:flex-start;margin:30px 0;
    padding:18px;background:var(--card);border:1px solid var(--border);
    border-radius:10px}
  .step .n{flex-shrink:0;width:32px;height:32px;border-radius:50%;
    background:var(--blue);color:#fff;font-weight:700;
    display:flex;align-items:center;justify-content:center;font-size:14px}
  .step .body{flex:1;min-width:0}
  .step h4{margin:0 0 4px;font-size:16px}
  .step p{margin:0 0 8px;font-size:14px;color:var(--text)}
  .step .tip{font-size:12px;color:var(--muted);font-style:italic;margin-top:6px}

  figure{margin:18px 0;border:1px solid var(--border);border-radius:8px;
    overflow:hidden;background:#fafbfc;text-align:center}
  /* Display each screenshot at no larger than its natural pixel size so small clips
     (sidebar, detail panels, waterfalls) stay crisp instead of being upscaled. */
  figure img{max-width:100%;height:auto;display:block;margin:0 auto;
    image-rendering:-webkit-optimize-contrast}
  figcaption{padding:8px 14px;font-size:12px;color:var(--muted);
    background:#fff;border-top:1px solid var(--border);text-align:left}

  .data-table{width:100%;border-collapse:collapse;margin:14px 0;
    background:var(--card);border:1px solid var(--border);border-radius:8px;overflow:hidden}
  .data-table th{background:var(--blue-50);color:var(--blue-dk);
    font-size:11px;text-transform:uppercase;letter-spacing:.06em;
    padding:8px 12px;text-align:left;border-bottom:1px solid var(--border)}
  .data-table td{padding:8px 12px;border-bottom:1px solid var(--border);font-size:14px;vertical-align:top}
  .data-table tr:last-child td{border-bottom:none}

  .callout{background:var(--blue-50);border-left:4px solid var(--blue);
    padding:14px 18px;border-radius:6px;margin:18px 0;font-size:14px}
  .callout strong{color:var(--blue-dk)}

  .footer-cta{background:linear-gradient(135deg,#0b1e54,#1d4ed8);color:#fff;
    padding:48px 22px;text-align:center;border-radius:12px;margin:48px 0 0}
  .footer-cta h3{font-size:24px;margin:0 0 8px;color:#fff;font-weight:800}
  .footer-cta p{color:rgba(255,255,255,.8);margin:0 0 22px;font-size:15px}
  .footer-cta a{background:#fff;color:var(--blue-dk);padding:12px 24px;
    border-radius:8px;font-weight:700;display:inline-block}
  .footer-cta a:hover{background:#bfdbfe;text-decoration:none}

  footer.page-footer{padding:24px 22px;text-align:center;font-size:12px;color:#9ca3af}

  .dashboard-card{background:var(--card);border:1px solid var(--border);
    border-radius:14px;overflow:hidden;display:flex;flex-direction:column;
    transition:box-shadow .15s,transform .15s}
  .dashboard-card:hover{box-shadow:0 8px 24px rgba(0,0,0,.08);transform:translateY(-2px)}
  .dashboard-card .thumb{aspect-ratio:16/9;background:#0b1e54;
    background-size:cover;background-position:top center;border-bottom:1px solid var(--border)}
  .dashboard-card .body{padding:20px 22px;display:flex;flex-direction:column;flex:1}
  .dashboard-card h3{margin:0 0 8px;font-size:18px;color:var(--blue-dk)}
  .dashboard-card .lede{color:var(--muted);font-size:13.5px;margin:0 0 14px;line-height:1.55;flex:1}
  .dashboard-card .meta{font-size:11px;color:var(--blue);
    text-transform:uppercase;letter-spacing:.08em;font-weight:700;margin-bottom:10px}
  .dashboard-card .actions{display:flex;gap:10px;margin-top:auto}
  .dashboard-card .actions a{padding:8px 14px;border-radius:6px;font-size:13px;font-weight:600;
    text-align:center;flex:1}
  .dashboard-card .actions .primary{background:var(--blue);color:#fff}
  .dashboard-card .actions .primary:hover{background:var(--blue-dk);text-decoration:none}
  .dashboard-card .actions .secondary{background:var(--blue-50);color:var(--blue-dk);
    border:1px solid var(--blue-lt)}
  .dashboard-card .actions .secondary:hover{background:var(--blue-lt);text-decoration:none}

  .toc{background:var(--card);border:1px solid var(--border);border-radius:10px;
    padding:14px 18px;margin:0 0 32px;font-size:13px;display:flex;gap:18px;flex-wrap:wrap}
  .toc strong{color:var(--blue-dk);margin-right:6px}
  .toc a{color:var(--text)}

  
  .group-heading{font-size:18px;font-weight:800;color:var(--blue-dk);
    margin:8px 0 4px;display:flex;align-items:center;gap:10px;letter-spacing:-.005em}
  .group-tag{display:inline-block;font-size:10px;font-weight:800;letter-spacing:.14em;
    text-transform:uppercase;padding:3px 9px;border-radius:12px}
  .group-tag-inv{background:#dcfce7;color:#15803d}
  .group-tag-ops{background:#dbeafe;color:#1e3a8a}
  .group-sub{color:var(--muted);font-size:13.5px;margin:0 0 14px}
  @media (max-width:720px){
    .hero h1{font-size:30px}
    .hero h2{font-size:24px}
    .hero .lede{font-size:15px}
    .step{padding:14px;gap:12px}
    main{padding:32px 16px}
    section h2{font-size:22px}
  }
"""

# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Helpers
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def page_shell(title: str, body: str) -> str:
    """Wrap body in shared HTML shell."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>{SHARED_CSS}</style>
</head>
<body>
<nav class="top-nav">
  <span class="logo">{MAPLE_SVG}</span>
  <a href="index.html" class="brand-name">{BRAND}</a>
  <span class="spacer"></span>
  <a href="index.html">Overview</a>
  <a href="performance-guide.html">Performance</a>
  <a href="signoffs-guide.html">Sign-offs</a>
  <a href="private-recon-guide.html">Private Recon</a>
  <a href="public-recon-guide.html">Public Recon</a>
  <a href="dealflow-guide.html">Dealflow</a>
  <a href="canoe-guide.html">Canoe</a>
</nav>
{body}
<footer class="page-footer">
  All names, fund identifiers and financial figures shown are fictional and have no relation to any real entity.
</footer>
</body>
</html>"""


def figure(src: str, caption: str) -> str:
    return f'<figure><img src="{SHOTS}/{src}" alt="{caption}" loading="lazy"><figcaption>{caption}</figcaption></figure>'


def step(n: int, title: str, body: str, tip: str = "", img: str = "", caption: str = "") -> str:
    img_html = figure(img, caption) if img else ""
    tip_html = f'<div class="tip">Tip &mdash; {tip}</div>' if tip else ""
    return f"""<div class="step">
  <div class="n">{n}</div>
  <div class="body"><h4>{title}</h4><p>{body}</p>{tip_html}{img_html}</div>
</div>"""


def feat(icon: str, title: str, body: str) -> str:
    return f'<div class="feat-card"><div class="icon">{icon}</div><h4>{title}</h4><p>{body}</p></div>'


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Landing page
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def build_landing() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">{BRAND} &middot; Investment Operations Demos</div>
    <h1>Six dashboards across both halves<br>of an investment office.</h1>
    <p class="lede">A working portfolio of internal tools spanning the two sides of the desk:
    <strong>four operations dashboards</strong> for the ops &amp; recon team (data reconciliation, sign-offs, document retrieval)
    and <strong>two investments dashboards</strong> for the investment team (performance reporting and the manager-research pipeline).
    Built to replace Excel pivots, PDF squinting, and the back-and-forth emails that start with &ldquo;does this number look right to you?&rdquo;</p>
    <div class="stats">
      <div class="stat"><div class="n">4</div><div class="l">Operations tools</div></div>
      <div class="stat"><div class="n">2</div><div class="l">Investment tools</div></div>
      <div class="stat"><div class="n">247</div><div class="l">Managers tracked</div></div>
      <div class="stat"><div class="n">1,400+</div><div class="l">Fund-period rows reconciled</div></div>
    </div>
    <div class="actions">
      <a href="performance.html" class="primary">Open a live demo &nbsp;&rsaquo;</a>
      <a href="#dashboards" class="secondary">Browse all six</a>
    </div>
  </div>
</div>

<main>

<section>
  <h2><span class="num">Why</span>The problems these solve</h2>
  <p class="sub">Investment offices run a handful of workflows that don't fit cleanly into any single SaaS tool. The six dashboards in this collection cover four of them &mdash; data reconciliation, performance reporting, document gathering, and dealflow tracking.</p>

  <h3>1. Reconciling three different &ldquo;systems of record&rdquo;</h3>
  <p>An investment team running a long-term capital pool typically pulls fund data from <strong>three independent systems</strong>:</p>
  <ul>
    <li><strong>An analytics platform</strong> (MSCI Caissa, Solovis, etc.) &mdash; the platform investment teams use to slice returns, run attribution, and produce board materials</li>
    <li><strong>An official system of record</strong> &mdash; usually a custodian (BNY, Northern Trust, State Street) holding the authoritative cash flows, NAV, and tax lots</li>
    <li><strong>The manager itself</strong> &mdash; quarterly capital account statements (PCAPs) and monthly factsheets, almost always PDFs</li>
  </ul>
  <p>None of these agree, and the gaps matter: a 3% difference on a $100M fund is $3M, and the recon team gets paged when it shows up in board materials. <strong>&rarr; Private Recon, Public Recon, Recon Sign-offs.</strong></p>

  <h3>2. Pulling stories out of a 23-page monthly PDF</h3>
  <p>The internal reporting team (typically operations or risk) publishes a 23-page Performance Report each month: cover page, summary tables, absolute and relative returns, dollar PnL, public and private valuation bridges, peer rankings, co-investments. The data is all there &mdash; but answering one specific question, like &ldquo;what was Manager X's FYTD vs benchmark, and how has that changed month over month?&rdquo; still means cross-referencing four tables on four pages and scrolling back through a folder of last quarter's PDFs. <strong>&rarr; Performance Report Dashboard.</strong></p>

  <h3>3. Finding the right document, fast</h3>
  <p>Capital calls, distribution notices, K-1s, audited financials &mdash; all flow into the team's document store (Canoe Intelligence is the market leader). The vendor's native UI works one-document-at-a-time, but the team's actual job is usually batch: &ldquo;pull every 2025 capital call from a specific sponsor, organized by fund, for the tax team.&rdquo; That's a several-hours-of-clicking exercise. Tax season multiplies it by a hundred. <strong>&rarr; Canoe Documents.</strong></p>

  <h3>4. Tracking the manager research pipeline</h3>
  <p>New manager research lives in scattered emails, Excel screening sheets, and people's memory. As the pipeline grows from a dozen to fifty active conversations, items drop &mdash; an intro thread goes cold, a diligence task gets assigned twice, a fund's target close slips by unnoticed. Onboarding a new analyst is slow; answering &ldquo;what's the status of Manager X's fund III?&rdquo; should not require pinging two people on Teams. <strong>&rarr; Dealflow Tracker.</strong></p>
</section>

<section id="dashboards">
  <h2><span class="num">Demos</span>The six dashboards</h2>
  <p class="sub">Grouped by which team uses them day to day. Click any card to open the live demo, or read the guide for the why, the data, the features, and a step-by-step walkthrough.</p>

  <h3 class="group-heading"><span class="group-tag group-tag-inv">Investments</span> Tools the portfolio team lives in</h3>
  <p class="group-sub">Read-and-decide tools &mdash; how the portfolio is doing, and who is next in the pipeline.</p>
  <div class="card-grid">

    <div class="dashboard-card">
      <div class="thumb" style="background-image:url({SHOTS}/perf-01-hero.png)"></div>
      <div class="body">
        <div class="meta">Multi-snapshot &middot; 245+ managers</div>
        <h3>Performance Report Dashboard</h3>
        <p class="lede">Interactive view of every monthly performance report. Cascading Month &rarr; Run Date pickers, manager detail panels with valuation waterfalls and benchmark deltas, peer rankings, and cross-snapshot trends &mdash; all from raw PDF inputs.</p>
        <div class="actions">
          <a href="performance.html" class="primary">Open demo</a>
          <a href="performance-guide.html" class="secondary">Read the guide</a>
        </div>
      </div>
    </div>

    <div class="dashboard-card">
      <div class="thumb" style="background-image:url({SHOTS}/deal-01-hero.png)"></div>
      <div class="body">
        <div class="meta">Pipeline &middot; Kanban &middot; Multi-user</div>
        <h3>Dealflow Tracker</h3>
        <p class="lede">FastAPI + SQLite pipeline tool for the manager-research team. Every prospective manager, every fund, every diligence task in one workspace &mdash; with Kanban-style task boards, comments, document uploads, and a fundraise calendar.</p>
        <div class="actions">
          <a href="dealflow/index.html" class="primary">Open demo</a>
          <a href="dealflow-guide.html" class="secondary">Read the guide</a>
        </div>
      </div>
    </div>

  </div>

  <h3 class="group-heading" style="margin-top:36px"><span class="group-tag group-tag-ops">Operations</span> Tools the ops &amp; recon team lives in</h3>
  <p class="group-sub">Reconciliation, sign-off, and document-retrieval tools &mdash; how the numbers get checked and the files get found.</p>
  <div class="card-grid">

    <div class="dashboard-card">
      <div class="thumb" style="background-image:url({SHOTS}/priv-01-hero.png)"></div>
      <div class="body">
        <div class="meta">Quarterly &middot; PCAP extraction</div>
        <h3>Private Fund Recon</h3>
        <p class="lede">Three-way reconciliation across MSCI, Backstop, and PDF capital account statements for ~160 private funds across multiple quarters. Includes a scatter explorer with selectable axes (any system &times; any metric) plus a column visibility picker.</p>
        <div class="actions">
          <a href="private-recon.html" class="primary">Open demo</a>
          <a href="private-recon-guide.html" class="secondary">Read the guide</a>
        </div>
      </div>
    </div>

    <div class="dashboard-card">
      <div class="thumb" style="background-image:url({SHOTS}/pub-01-hero.png)"></div>
      <div class="body">
        <div class="meta">Monthly &middot; Returns &amp; PnL</div>
        <h3>Public Fund Recon</h3>
        <p class="lede">Same recon engine for publicly traded funds &mdash; 11 metrics per system (returns + PnL across MTD, YTD, FYTD, 1Y, 3Y), 33 metric columns total. Column picker hides 22 columns by default for a clean monthly review view.</p>
        <div class="actions">
          <a href="public-recon.html" class="primary">Open demo</a>
          <a href="public-recon-guide.html" class="secondary">Read the guide</a>
        </div>
      </div>
    </div>

    <div class="dashboard-card">
      <div class="thumb" style="background-image:url({SHOTS}/sign-01-hero.png)"></div>
      <div class="body">
        <div class="meta">Sign-off workflow &middot; Multi-source recon</div>
        <h3>Recon Sign-offs Dashboard</h3>
        <p class="lede">Compares the MSCI Excel export against the Backstop PDF row-by-row, tinted by tolerance severity. Reviewers click a manager, read the auto-generated likely-cause hints, leave a note, and sign off. Approvals persist to a shared file the whole team reads.</p>
        <div class="actions">
          <a href="signoffs.html" class="primary">Open demo</a>
          <a href="signoffs-guide.html" class="secondary">Read the guide</a>
        </div>
      </div>
    </div>

    <div class="dashboard-card">
      <div class="thumb" style="background-image:url({SHOTS}/canoe-01-hero.png)"></div>
      <div class="body">
        <div class="meta">API client &middot; NL search &middot; Voice input</div>
        <h3>Canoe Documents</h3>
        <p class="lede">Natural-language search and one-click batch downloads over the team's Canoe document store. Type &ldquo;all 2025 capital calls from Stonehaven Group&rdquo; and Claude turns it into a Canoe filter; results stream in; download arrives pre-organized.</p>
        <div class="actions">
          <a href="canoe/index.html" class="primary">Open demo</a>
          <a href="canoe-guide.html" class="secondary">Read the guide</a>
        </div>
      </div>
    </div>

  </div>
</section>

<section>
  <h2><span class="num">How</span>Engineering notes</h2>
  <div class="callout" style="border-left-color:#16a34a;background:#dcfce7">
    <strong style="color:#166534">LLM-powered PCAP extraction.</strong>
    The recon dashboards don't ask the user to re-key numbers from a PDF. An LLM (Anthropic Claude) reads every quarterly capital account statement and extracts the seven fields the recon team needs &mdash; commitment, unfunded, paid-in, distributions, NAV, DPI, TVPI &mdash; with a per-field confidence score and the verbatim source snippet. The same workflow at a typical mid-sized investment office is outsourced to a data-extraction vendor (Canoe, Backstop's PCAP service, Cogent) at <strong>tens to hundreds of thousands of dollars per year</strong> in subscription and per-statement fees. Here it's a few cents per PDF and runs as part of the same Python pipeline that builds the dashboards.
  </div>
  <p>All six dashboards run <strong>fully client-side in the demo</strong> &mdash; no backend, no build pipeline, no framework at runtime. The first four are a single self-contained HTML file each with the data baked into a <code>const</code> block. The Dealflow tracker is a folder of ~200 pre-rendered HTML pages. The Canoe dashboard is its original frontend plus a fake-fetch shim that serves anonymized API responses from an inline JS object. Three properties that matter on shared drives and SharePoint:</p>
  <ul>
    <li><strong>Portable.</strong> Drop the file anywhere &mdash; SharePoint, Slack, Netlify, a USB stick &mdash; and it just works.</li>
    <li><strong>Versionable.</strong> A snapshot is one file. <code>git log</code> on a folder of them gives a complete audit trail of what every report said at every point in time.</li>
    <li><strong>Offline-friendly.</strong> No CDN dependencies, no API calls, no auth flows. Open the file, see the data.</li>
  </ul>
  <p>The data side is a Python pipeline: pdfplumber for table extraction, SQLAlchemy + SQLite for the recon stores, the Anthropic API for ambiguous PDF fields with confidence scores, rapidfuzz for cross-system manager matching. The dashboards in this demo collection are produced by an <code>build_demos.py</code> script that takes the production data, anonymises all identifying names with mountain-themed pseudonyms, and jitters every financial figure by &plusmn;5&ndash;15%.</p>
</section>

<div class="footer-cta">
  <h3>Pick one and dive in</h3>
  <p>Each dashboard's guide page covers the problem, the data, the salient features, and a step-by-step walkthrough.</p>
  <a href="#dashboards">See all six dashboards</a>
</div>

</main>
"""
    return page_shell(f"{BRAND} &middot; Analytics Demos", body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Performance Report guide
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def build_perf_guide() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Dashboard 1 of 4 &middot; Multi-snapshot &middot; PDF &rarr; Interactive</div>
    <h2>Performance Report Dashboard</h2>
    <p class="lede">A multi-snapshot interactive view of monthly performance reports. Cascading Month &rarr; Run Date pickers, manager detail panel with valuation waterfalls, benchmark deltas, and peer rankings &mdash; all rendered from raw PDF inputs that nobody wants to read.</p>
    <div class="stats">
      <div class="stat"><div class="n">245+</div><div class="l">Managers per report</div></div>
      <div class="stat"><div class="n">15+</div><div class="l">Historical snapshots</div></div>
      <div class="stat"><div class="n">4</div><div class="l">Sections rendered</div></div>
      <div class="stat"><div class="n">~350KB</div><div class="l">Self-contained HTML</div></div>
    </div>
    <div class="actions">
      <a href="performance.html" class="primary">Open live demo &nbsp;&rsaquo;</a>
      <a href="index.html" class="secondary">&lsaquo; All dashboards</a>
    </div>
  </div>
</div>

<main>
<div class="toc">
  <strong>On this page:</strong>
  <a href="#why">Why it exists</a>
  <a href="#data">Data sources</a>
  <a href="#features">Salient features</a>
  <a href="#guide">How to use</a>
</div>

<section id="why">
  <h2><span class="num">01</span>Why this exists</h2>
  <p>Every month the internal reporting team (usually operations or risk) publishes a 23-page Performance Report PDF: cover, summary tables, absolute &amp; relative returns, dollar PnL, public &amp; private valuation bridges, peer rankings, co-investments. Each section is a wall of tables. <strong>Pulling any one manager's story</strong> &mdash; "what was Manager X's FYTD vs benchmark, and how has that changed month over month?" &mdash; means cross-referencing four tables on four pages and scrolling back through a folder of last quarter's PDFs.</p>
  <p>The investment team needs to answer that question fast, often in front of the CIO or the board. The dashboard turns 23 pages of static tables into one interactive screen where every manager is one click away.</p>
  <div class="callout">
    <strong>Concrete pain killed:</strong> "Get me Manager X's last six months of FYTD returns vs. their benchmark, plus their valuation bridge for the current quarter" used to be ~20 minutes of scrolling. It's now ~5 seconds.
  </div>
</section>

<section id="data">
  <h2><span class="num">02</span>Data sources &amp; pipeline</h2>
  <p>The dashboard is built by a single Python script (<code>build_dashboard.py</code>) that walks a folder of PDFs and produces one self-contained HTML file.</p>
  <table class="data-table">
    <thead><tr><th>Source</th><th>Format</th><th>What it gives us</th></tr></thead>
    <tbody>
      <tr><td>Monthly Performance Report</td><td>PDF (15+ tables)</td><td>Returns, NAV, weights, valuation bridges, PnL, peer rank</td></tr>
      <tr><td>Manager Aliases file</td><td>JSON (optional)</td><td>Collapses fund rebrands across snapshots</td></tr>
      <tr><td>Internal CRM (live mode)</td><td>HTTP API</td><td>Meeting notes &amp; research linked to each manager</td></tr>
    </tbody>
  </table>
  <p>Per-section parsing is pdfplumber + careful column-count invariants. The Summary table has 6 columns, Absolute % Returns has 7, the public valuation bridge has 11, and the private bridge has 13. Each parser knows exactly how many trailing numerics to pop off each line and what to do with the leftover label. Benchmark rows ("Russell 3000", "MSCI ACWI") need a second reparse at 5 columns so trailing digits in the benchmark name aren't eaten as data.</p>
  <p>Fuzzy matching links each parsed manager to the internal CRM record (~1,150 entries) with a combined SequenceMatcher + token-set + brand-prefix score. Current match rate: <strong>235 of 245 (96%)</strong>; the unmatched ones are typically tiny side-pockets and terminated funds.</p>
</section>

<section id="features">
  <h2><span class="num">03</span>Salient features</h2>
  <div class="card-grid">
    {feat("&#x1F4C5;", "Multi-snapshot browser", "Cascading Month &rarr; Run Date dropdowns let you switch between any historical report instantly. Every section re-renders with the picked snapshot's data.")}
    {feat("&#x1F50D;", "Manager detail panel", "Click any manager in any section and the right pane shows: hero stats, valuation bridge (waterfall), returns vs benchmark, dollar PnL, flows &amp; drivers, contribution to LTP, and recent CRM notes.")}
    {feat("&#x1F4C8;", "Peer rank by sub-class", "Each manager's rank within its sub-asset-class is computed live (e.g. &quot;#1 of 9 in U.S. Equity&quot;) and shown alongside their hero stats.")}
    {feat("&#x26A1;", "Cross-snapshot trends", "Click &quot;Trends&quot; in the sidebar to see LTP NAV and FYTD returns charted across every historical report &mdash; one line per asset class.")}
    {feat("&#x1F517;", "CRM integration", "Live mode hits the internal CRM at <code>localhost:8080</code> and surfaces matched meeting notes inline. Static mode (this demo) hides the CRM widgets gracefully.")}
    {feat("&#x1F517;", "Aliases for rebrands", "Optional <code>manager_aliases.json</code> collapses fund renames across snapshots so trend lines don't break when a manager rebrands mid-year.")}
  </div>
  <p>An important design choice: <strong>the waterfall chart always renders if bridge data exists for the manager</strong>, even if you clicked them from the Returns or PnL tables. One consistent panel shape across sections.</p>
</section>

<section id="guide">
  <h2><span class="num">04</span>How to use it</h2>
  <p class="sub">The walkthrough below assumes the demo is open at <a href="performance.html">performance.html</a>.</p>

  {step(1, "Land on the Summary section",
        "The default view is the Performance Summary &mdash; four tables stacked top-to-bottom: Headline Returns, NAV &amp; Weights by Asset Class, Modified Dietz Absolute Returns, and Modified Dietz Relative Returns. Each row is one asset class or sub-asset-class.",
        tip="The current snapshot is shown in the top-right hero bar (e.g. &quot;As of 31-Mar-2026, Source: PDF + Backstop&quot;).",
        img="perf-01-hero.png", caption="Default landing view &mdash; Performance Summary section with four stacked tables.")}

  {step(2, "Switch between historical snapshots",
        "Use the Month and Run Date dropdowns in the top-right of the hero. Picking a different month re-renders every section with that snapshot's data &mdash; tables, manager detail panel, trends, the lot.",
        tip="Run dates are nested under each month, so you can see exactly which version of a month's report you're looking at (final vs. preliminary).",
        img="perf-10-snapshot-picker.png", caption="Snapshot picker in the hero bar &mdash; cascading Month / Run Date dropdowns.")}

  {step(3, "Navigate sections from the left sidebar",
        "Six sections live in the sidebar: Performance Summary, Absolute % Returns, Absolute $ PnL, Valuation Bridges, Trends, Compare Snapshots, Manager Aliases. The active section is highlighted; click another to swap the main panel.",
        img="perf-02-sidebar.png", caption="Sidebar navigation &mdash; section list plus build stamp at the bottom.")}

  {step(4, "Open the Absolute % Returns view",
        "The most-used section. Each manager row shows NAV, Unfunded, MTD, YTD, FYTD, 1Y, and 3Y returns alongside their benchmark. Color-tinted by sub-asset-class headers so the hierarchy is visually obvious.",
        img="perf-05-abs-returns.png", caption="Absolute % Returns &mdash; manager-level returns grouped by sub-asset class.")}

  {step(5, "Drill into a manager",
        "Click any manager row in any table. The right-hand detail pane fills with their full profile: name &amp; asset class crumb, four hero stats (NAV, Weight, FYTD %, 1Y %), valuation bridge waterfall, returns-vs-benchmark line chart, dollar PnL by period, flow drivers, and contribution to total LTP in basis points.",
        tip="Private fund managers also get TVPI &amp; IRR cards plus vintage / age / commitment / unfunded-percent.",
        img="perf-03-manager-detail.png", caption="Manager detail panel filled after clicking a row.")}

  {step(6, "Read the valuation bridge",
        "Every waterfall has the same five-step shape: <strong>Start NAV &rarr; inflows &rarr; outflows &rarr; PnL / MV Change &rarr; End NAV</strong>. The labels swap by fund type &mdash; public funds show <em>Subscriptions &rarr; Redemptions &rarr; PnL</em>, private funds show <em>Calls &rarr; Distributions &rarr; MV Change</em>. Private funds also display vintage, TVPI, and IRR summary cards above the waterfall.",
        img="perf-08-waterfall.png", caption="Valuation bridge close-up &mdash; five bars: Start NAV, two cash-flow components, PnL, End NAV.")}

  {step(7, "Jump to PnL or Bridges",
        "The Absolute $ PnL section shows dollar contribution to LTP (NAV-weighted) so you can quickly see who moved the needle this month. The Valuation Bridges section gives you the full bridge tables for every fund on one screen.",
        img="perf-06-abs-pnl.png", caption="Absolute $ PnL section &mdash; dollar contributions per manager.")}

  {step(8, "Look at cross-snapshot trends",
        "The Trends section breaks out of the single-snapshot view. Pick LTP NAV or FYTD return and you get a line chart per asset class across every snapshot ingested. Hover any point to see the exact value and snapshot date.",
        img="perf-09-trends.png", caption="Trends section &mdash; cross-snapshot lines for total LTP and per asset class.")}

  {step(9, "Resize the panes",
        "Drag the green vertical bars between the sidebar, main panel, and detail panel to give yourself more room. Double-click a bar to reset that pane to its default width. Widths persist in <code>localStorage</code> per browser.",
        tip="Useful when you're focused on the detail panel and want to shrink the table on the left.")}

  {step(10, "Export the current view",
        "The CSV button next to the snapshot picker downloads whatever's currently on screen as a CSV. Useful for pasting into emails or board materials without re-extracting from the PDF.",
        tip="In live mode (not this demo) the export also includes the matched CRM document IDs as a trailing column.")}
</section>

<div class="footer-cta">
  <h3>Open the live demo</h3>
  <p>Click any manager, drag any pane, switch any snapshot &mdash; it's all wired up.</p>
  <a href="performance.html">Open Performance Dashboard &rsaquo;</a>
</div>

</main>
"""
    return page_shell(f"Performance Report &middot; Guide &middot; {BRAND}", body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Sign-offs guide
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def build_signoffs_guide() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Dashboard 2 of 4 &middot; Sign-off workflow &middot; Multi-source recon</div>
    <h2>Recon Sign-offs Dashboard</h2>
    <p class="lede">Side-by-side reconciliation of MSCI Excel against the Backstop PDF, with severity-tinted cells, auto-generated likely-cause hints, manager-level sign-off forms, and shared persistence for the whole team to see.</p>
    <div class="stats">
      <div class="stat"><div class="n">221</div><div class="l">Manager leaves reconciled</div></div>
      <div class="stat"><div class="n">6</div><div class="l">Metrics per row</div></div>
      <div class="stat"><div class="n">4</div><div class="l">Severity tiers</div></div>
      <div class="stat"><div class="n">&plusmn;5 bps</div><div class="l">Default returns tolerance</div></div>
    </div>
    <div class="actions">
      <a href="signoffs.html" class="primary">Open live demo &nbsp;&rsaquo;</a>
      <a href="index.html" class="secondary">&lsaquo; All dashboards</a>
    </div>
  </div>
</div>

<main>
<div class="toc">
  <strong>On this page:</strong>
  <a href="#why">Why it exists</a>
  <a href="#data">Data sources</a>
  <a href="#features">Salient features</a>
  <a href="#guide">How to use</a>
</div>

<section id="why">
  <h2><span class="num">01</span>Why this exists</h2>
  <p>Monthly close: the team has two numbers for everything &mdash; what MSCI says, and what Backstop says. They don't match. Some differences are noise (rounding to one decimal on a $1B portfolio is &plusmn;$50K per row), some are real (a manager booked a redemption on the 30th but the PDF was generated on the 28th), some are bugs (a feeder fund was rolled up on one side but not the other).</p>
  <p>Before this dashboard the workflow was a 200-row Excel with a "comments" column. People forgot which rows they'd checked, two reviewers signed off the same row independently with conflicting notes, and stale sign-offs from the previous month carried over silently when the new MSCI export landed.</p>
  <div class="callout">
    <strong>Concrete pain killed:</strong> Sign-off state used to live in tribal memory and one person's Excel. Now it's in a shared file the whole team sees, with timestamps, owners, and stale-signoff detection that fires when the underlying numbers move after you signed off.
  </div>
</section>

<section id="data">
  <h2><span class="num">02</span>Data sources &amp; pipeline</h2>
  <table class="data-table">
    <thead><tr><th>Side</th><th>Source</th><th>Pulls</th></tr></thead>
    <tbody>
      <tr><td>System A (left)</td><td>MSCI Performance Overview Export</td><td>xlsx &mdash; market value, MTD/YTD/FYTD/1Y/3Y returns, hierarchy via indent levels</td></tr>
      <tr><td>System B (right)</td><td>Backstop Performance Report</td><td>PDF &mdash; same metrics, parsed with pdfplumber</td></tr>
      <tr><td>Sign-off state</td><td><code>signoffs.js</code></td><td>Shared file on the team drive (one JS object keyed by ac/sub/manager)</td></tr>
    </tbody>
  </table>
  <p>The Python build script walks both sources, normalises asset-class names (so "Credit &amp; Fixed Income" on one side matches "Fixed Income" on the other), flattens the four-level Excel hierarchy down to the three the PDF uses, and joins each row with fuzzy matching. Special cases handled: rollup feeders (one MSCI row vs. multiple Backstop rows or vice versa), unmatched rows on either side, and benchmark-only rows.</p>
  <p>Per row the dashboard computes a <strong>delta</strong> and an <strong>effective delta</strong> &mdash; the effective delta accounts for the PDF's 1-decimal rounding precision (returns within &plusmn;5 bps, market value within &plusmn;$50K per row are treated as equal). The severity tier (<span class="pill ok">OK</span> <span class="pill warn">Warn</span> <span class="pill bad">Alert</span> <span class="pill">Missing</span>) is then assigned by metric-specific thresholds you can tune in the UI.</p>
</section>

<section id="features">
  <h2><span class="num">03</span>Salient features</h2>
  <div class="card-grid">
    {feat("&#x1F4D1;", "Hierarchical view", "Asset Class &rarr; Sub-class &rarr; Manager. Expand-to-sub or expand-all buttons let you zoom in on just one segment or see everything.")}
    {feat("&#x1F3AF;", "Severity tinting", "Every cell is coloured by how far out of tolerance its delta is. <span class=&quot;pill ok&quot;>OK</span> rows stay white; <span class=&quot;pill warn&quot;>Warn</span> rows tint amber; <span class=&quot;pill bad&quot;>Alert</span> rows tint red; one-sided rows show as <span class=&quot;pill&quot;>Missing</span>.")}
    {feat("&#x1F4DD;", "Sign-off workflow", "Click a manager &rarr; detail panel opens &rarr; you see side-by-side values, leave a note, assign an owner, click &quot;Sign off&quot;. State is timestamped and saved.")}
    {feat("&#x1F4A1;", "Likely-cause hints", "For each unresolved row the engine generates plain-English hypotheses: &quot;MV differs but returns match &mdash; likely a valuation timing or FX or cash treatment difference.&quot; Six rule families cover the common cases.")}
    {feat("&#x1F501;", "Stale-signoff detection", "When the source data changes after you signed off, the row is flagged as stale until you re-validate. Prevents last month's approval from carrying forward silently.")}
    {feat("&#x1F39A;", "Tunable thresholds", "MV warn/alert, MV-relative warn/alert, and return warn/alert thresholds are all user-configurable and persist in <code>localStorage</code>.")}
    {feat("&#x1F50D;", "Multi-filter", "Drop-down: all rows / only warn-or-alert / only alerts / any metric out of tolerance / only unresolved / only one-sided. Plus a free-text search for manager names.")}
    {feat("&#x1F4BE;", "Shared file persistence", "Sign-offs save back to <code>signoffs.js</code> on the team drive. Anyone who opens the dashboard sees the latest state. Reviewer A's sign-off appears on Reviewer B's screen on next refresh.")}
  </div>
</section>

<section id="guide">
  <h2><span class="num">04</span>How to use it</h2>
  <p class="sub">Demo URL: <a href="signoffs.html">signoffs.html</a>. In the live version sign-offs persist to a shared file; in this demo they persist to your browser's localStorage.</p>

  {step(1, "Open the dashboard and orient yourself",
        "Top bar shows the period (As of MM/DD/YYYY) and the source labels &mdash; &quot;Backstop PDF&quot; vs &quot;MSCI Excel&quot;. The toolbar below has a metric switcher (Market Value / MTD / YTD / FYTD / 1Y / 3Y), a filter dropdown, a search box, and the threshold settings.",
        img="sign-01-hero.png", caption="Default view &mdash; hierarchical table with severity-tinted delta column.")}

  {step(2, "Read the row layout",
        "Each row shows: a checkbox (sign-off state), the manager name with its asset-class crumb, MSCI value, Backstop value, raw delta, percent delta, and the match-type chip (direct / rollup / split / unmatched). Cell tint shows severity at a glance.",
        img="sign-02-table.png", caption="Table close-up &mdash; severity tints, match-type chips, hierarchy indentation.")}

  {step(3, "Filter to only what needs attention",
        "Open the Filter dropdown and pick &quot;Only unresolved&quot; to hide rows already signed off. Or pick &quot;Any metric out of tolerance&quot; to surface rows where any of the six metrics (not just the current one) is flagged. Combine with the search box to scope further.",
        tip="The filter dropdown auto-expands the tree to the level where unresolved rows live, so you don't have to manually drill down.",
        img="sign-05-filter-unresolved.png", caption="Filter applied &mdash; only unresolved manager rows remain.")}

  {step(4, "Open a manager's detail panel",
        "Click any manager row. The right-hand pane shows: manager name + asset class header, side-by-side values for all six metrics (MV, MTD, YTD, FYTD, 1Y, 3Y) with deltas and effective deltas, the likely-cause hints, and the sign-off form.",
        img="sign-03-detail-panel.png", caption="Detail panel for a manager &mdash; side-by-side values, hints, sign-off form.")}

  {step(5, "Read the auto-generated hints",
        "Below the side-by-side values, the dashboard lists plain-English hypotheses for what could explain the deltas. Examples: &quot;Market value differs materially but returns match &mdash; likely a valuation-timing, FX, or cash/accrual treatment difference&quot; or &quot;Period may predate the manager's inception in Backstop.&quot; Six rule families cover most cases.",
        tip="The hints are heuristic, not authoritative &mdash; use them as a starting point. They're suggestive enough to short-circuit the obvious cases.")}

  {step(6, "Sign the row off",
        "In the sign-off form: pick an owner from the dropdown, type a note explaining what you concluded, click the checkbox. The row is now timestamped to you. The dashboard captures a snapshot of the deltas at sign-off time &mdash; if those numbers change later, the row goes stale and re-prompts.",
        img="sign-08-signed-row.png", caption="A signed-off row &mdash; checkbox ticked, owner assigned, note saved.")}

  {step(7, "Tune the tolerance thresholds",
        "Open the Thresholds details panel (top of the toolbar). You can edit: MV warn/alert (absolute dollar), MV warn/alert (relative %), and return warn/alert (basis points). Defaults are conservative; adjust based on what your CIO cares about. Reset button restores defaults.",
        img="sign-04-thresholds.png", caption="Thresholds panel &mdash; per-metric warn/alert cutoffs.")}

  {step(8, "Save to the shared drive",
        "In the live version, when you've completed your sign-offs the &quot;Save to shared drive&quot; button downloads an updated <code>signoffs.js</code>. Drop it back into the shared folder, and the rest of the team sees your sign-offs on their next reload. The save button is disabled until you have unsaved changes &mdash; an &quot;All saved&quot; indicator confirms when you're sync'd.",
        tip="In this demo, sign-offs persist to your browser's localStorage instead of a shared file, so they're per-machine.",
        img="sign-07-toolbar.png", caption="Toolbar &mdash; metric switcher, filter, search, save indicator.")}
</section>

<div class="footer-cta">
  <h3>Try it &mdash; click a row, leave a note, watch it sign off</h3>
  <p>State persists in your browser; refresh and your sign-offs are still there.</p>
  <a href="signoffs.html">Open Sign-offs Dashboard &rsaquo;</a>
</div>

</main>
"""
    return page_shell(f"Recon Sign-offs &middot; Guide &middot; {BRAND}", body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Private Recon guide
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def build_private_guide() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Dashboard 3 of 4 &middot; Quarterly &middot; PCAP extraction</div>
    <h2>Private Fund Recon</h2>
    <p class="lede">Three-way reconciliation for ~160 private fund positions across MSCI, Backstop, and PDF capital account statements (PCAPs). Includes a scatter-plot explorer with selectable X/Y systems and metrics, plus a column-visibility picker so you only see what matters.</p>
    <div class="stats">
      <div class="stat"><div class="n">161</div><div class="l">Private funds</div></div>
      <div class="stat"><div class="n">3</div><div class="l">Quarterly periods</div></div>
      <div class="stat"><div class="n">3</div><div class="l">Source systems</div></div>
      <div class="stat"><div class="n">7</div><div class="l">Metrics per system</div></div>
    </div>
    <div class="actions">
      <a href="private-recon.html" class="primary">Open live demo &nbsp;&rsaquo;</a>
      <a href="index.html" class="secondary">&lsaquo; All dashboards</a>
    </div>
  </div>
</div>

<main>
<div class="toc">
  <strong>On this page:</strong>
  <a href="#why">Why it exists</a>
  <a href="#data">Data sources</a>
  <a href="#features">Salient features</a>
  <a href="#guide">How to use</a>
</div>

<section id="why">
  <h2><span class="num">01</span>Why this exists</h2>
  <p>Private funds report quarterly via capital account statements (PCAPs) &mdash; PDFs that arrive separately for every fund, in every fund's own template. By the time they're loaded into Backstop and then aggregated into MSCI's quarterly export, three versions of the truth exist for each fund:</p>
  <ul>
    <li><strong>The PCAP itself</strong> &mdash; what the GP says</li>
    <li><strong>Backstop's snapshot</strong> &mdash; what the back office booked</li>
    <li><strong>MSCI's export</strong> &mdash; what the analytics platform shows</li>
  </ul>
  <p>For 160+ funds, manually reading three sources and tracking which ones agree is a multi-day quarterly exercise. This dashboard collapses it into <strong>one screen with a scatter plot and a filterable table</strong>. A glance tells you which funds agree (dots on the diagonal) and which ones don't.</p>
  <div class="callout">
    <strong>Concrete pain killed:</strong> The quarterly private fund recon used to be a three-day exercise across Excel, the PCAP folder, and the Backstop UI. The dashboard shows you the problem funds in seconds.
  </div>
</section>

<section id="data">
  <h2><span class="num">02</span>Data sources &amp; pipeline</h2>
  <p>This dashboard is a static snapshot of a live FastAPI + SQLite backend. The live version supports adding annotations, marking cells crossed-off, and proposing fix transactions; the demo shows the read-only view.</p>
  <table class="data-table">
    <thead><tr><th>Source</th><th>Format</th><th>Tables touched</th></tr></thead>
    <tbody>
      <tr><td>MSCI quarterly export</td><td>Excel</td><td><code>msci_snapshot</code> &mdash; commitment, unfunded, paid-in, distributions, NAV, TVPI, DPI</td></tr>
      <tr><td>Backstop holdings export</td><td>Excel</td><td><code>backstop_snapshot</code> &mdash; same 7 metrics + manager name + matched-by</td></tr>
      <tr><td>Capital account statements</td><td>~100 PDFs per quarter</td><td><code>pdf_extraction</code> &mdash; same 7 metrics extracted via the Anthropic API with confidence scores</td></tr>
      <tr><td>Fund metadata</td><td>Backstop master list</td><td><code>fund</code> &mdash; fund name, asset class, vintage, currency, canonical name</td></tr>
    </tbody>
  </table>
  <div class="callout" style="border-left-color:#16a34a;background:#dcfce7">
    <strong style="color:#166534">The PCAP extraction replaces a vendor contract.</strong>
    Reading capital account statements is the part of fund-ops most firms outsource. Vendors like Canoe Intelligence, Backstop's PCAP service, and Cogent build entire businesses around it &mdash; an investment office of this size typically pays <strong>$50k&ndash;$300k+ per year</strong> in subscription fees, plus per-statement charges on top, for the same work. Here the pipeline reads every PCAP directly through the Anthropic API, returns a structured object the recon engine can join against MSCI and Backstop in real time, and costs roughly <strong>a few cents per statement</strong>.
  </div>
  <p>For each PDF the LLM is asked to produce a structured JSON: commitment, unfunded, paid-in since inception, distributions since inception, ending NAV, DPI, TVPI. Every field comes back with a page reference, the verbatim text snippet it was pulled from, and a confidence label (high / medium / low). Low-confidence extractions get flagged for human verification in the dashboard's live mode &mdash; so the auto-extraction is fast where the PDF is unambiguous and conservative where it isn't. The verbatim snippet means a reviewer can audit any number back to the page and line in the original statement.</p>
  <p>Funds are matched across sources using a cascade: MSCI ID first (when present), then Cambridge ID, then BNY IAS account number, then fuzzy name match. The match method is stored alongside the snapshot so the recon team can see how confident the join is.</p>
</section>

<section id="features">
  <h2><span class="num">03</span>Salient features</h2>
  <div class="card-grid">
    {feat("&#x1F4CA;", "Scatter plot explorer", "Pick any X system, any Y system, and any of seven metrics &mdash; the scatter re-plots in real time. Dots on the dashed diagonal agree perfectly; off-diagonal dots are the recon gaps.")}
    {feat("&#x1F39A;", "Column visibility picker", "21 metric columns plus 4 static columns. The picker opens from the toolbar; check or uncheck any column. Selections persist in localStorage and group colspans auto-update.")}
    {feat("&#x1F4D0;", "Column resizers", "Drag the right edge of any column header to resize. Double-click the grip to reset to auto width. Works even with the grouped two-row header.")}
    {feat("&#x1F4C5;", "Period selector", "Switch between quarterly periods (e.g. 2025-06-30 &rarr; 2025-09-30 &rarr; 2025-12-31). The scatter, status cards, and table all re-render.")}
    {feat("&#x1F50D;", "Asset class filter + search", "Drop down to filter to one asset class (Buyout, Growth, Venture, Real Assets, etc.) or type a fund name in the search box to scope the table.")}
    {feat("&#x1F3F7;", "Status badges", "Each fund is auto-tagged: <span class=&quot;pill ok&quot;>Match</span> (&le; 5% delta) &middot; <span class=&quot;pill warn&quot;>Variance</span> (5&ndash;20%) &middot; <span class=&quot;pill bad&quot;>Mismatch</span> (&gt; 20%) &middot; <span class=&quot;pill&quot;>Unmatched</span> (one side missing).")}
  </div>
</section>

<section id="guide">
  <h2><span class="num">04</span>How to use it</h2>
  <p class="sub">Demo URL: <a href="private-recon.html">private-recon.html</a>.</p>

  {step(1, "Land on the dashboard",
        "Top is the brand strip and period selector (defaults to the most recent quarter). Below: four summary cards (funds shown / match / variance / mismatch), then the scatter plot, then the table.",
        img="priv-01-hero.png", caption="Default view &mdash; toolbar, summary cards, scatter, table.")}

  {step(2, "Read the scatter plot",
        "X axis defaults to MSCI NAV ($M), Y axis to Backstop NAV ($M). The dashed line is y = x &mdash; any dot on it means the two systems agree perfectly. Dots are colour-coded by match status. Hover any dot to see the fund's name and exact MSCI and Backstop NAV.",
        img="priv-02-scatter.png", caption="Scatter plot &mdash; MSCI NAV (x) vs Backstop NAV (y), with diagonal reference line.")}

  {step(3, "Switch the metric",
        "Use the Metric dropdown above the scatter. NAV is the default; you can also pick Commitment, Unfunded, Paid-in, Distributions, TVPI, or DPI. The axes auto-relabel and switch between $M (for cash metrics) and x-multiples (for TVPI/DPI).",
        img="priv-03-scatter-tvpi.png", caption="Scatter switched to TVPI &mdash; axes auto-update to x-multiples.")}

  {step(4, "Compare different system pairs",
        "Change the X or Y dropdown to compare any two systems. MSCI vs PCAP highlights where the analytics platform disagrees with the manager's own statement; Backstop vs PCAP highlights back-office data-entry differences.",
        img="priv-04-scatter-pcap.png", caption="Scatter switched to MSCI vs PCAP &mdash; shows where MSCI disagrees with the manager's statement.")}

  {step(5, "Browse the full table",
        "Below the scatter, every fund has its own row. Three super-headers group the columns: MSCI (blue), Backstop (amber), PCAP (violet). Inside each group: Commitment, Unfunded, Paid-in, Distributions, NAV, TVPI, DPI &mdash; 7 metric columns per system.",
        img="priv-05-table.png", caption="Table close-up &mdash; grouped headers and colour-tinted cells per system.")}

  {step(6, "Open the column visibility picker",
        "Top-right of the toolbar, click the Columns dropdown. A panel appears with every column grouped by system. PCAP commitment, unfunded, paid-in, and distributions are hidden by default (because the source data is sparse for those fields). Uncheck any column to hide it; group super-headers auto-update.",
        tip="Selections persist per-page in localStorage. Use the Reset button to restore the original defaults.",
        img="priv-06-column-picker.png", caption="Column picker open &mdash; per-group checkboxes for all 25 columns.")}

  {step(7, "Resize columns to taste",
        "Drag the right edge of any column header. The cursor turns into a resize handle. Double-click to reset to auto width. Useful when fund names get long.",
        tip="Resizing works under the grouped header too &mdash; the JS attaches grips to the leaf row, not the super-header row.")}

  {step(8, "Filter by period &amp; asset class",
        "Pick a different period from the leftmost dropdown to see prior quarters. Pick an asset class (Buyout, Growth, etc.) to scope the table to one strategy. The scatter and summary cards re-render in sync.",
        img="priv-08-filtered.png", caption="Filtered to one asset class &mdash; scatter and table both scoped.")}

  {step(9, "Search by fund name",
        "Type into the Filter box to scope by fund name (or asset class substring). Useful for finding a single fund quickly when you have 160 to choose from.",
        img="priv-07-toolbar.png", caption="Toolbar &mdash; period, search, asset-class filter, column picker.")}

  {step(10, "Read the summary cards",
        "The four cards at the top tell you the state of the recon at a glance: how many funds are shown after filters, how many match, how many have variance (5&ndash;20%), how many mismatch (&gt; 20%). Cards re-count on every filter change.",
        img="priv-09-cards.png", caption="Summary stats &mdash; counts of funds shown, matched, variance, mismatch.")}
</section>

<div class="footer-cta">
  <h3>Click a dot, drag a column, switch a metric</h3>
  <p>The scatter, picker, and resizers are all live.</p>
  <a href="private-recon.html">Open Private Recon &rsaquo;</a>
</div>

</main>
"""
    return page_shell(f"Private Fund Recon &middot; Guide &middot; {BRAND}", body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Public Recon guide
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def build_public_guide() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Dashboard 4 of 4 &middot; Monthly &middot; Returns &amp; PnL</div>
    <h2>Public Fund Recon</h2>
    <p class="lede">Same recon engine as the private-fund dashboard, retuned for publicly traded vehicles. Tracks 11 metrics per system across MSCI, Backstop, and PCAP &mdash; 33 metric columns in total, plus a column picker that hides 22 by default for a clean monthly review view.</p>
    <div class="stats">
      <div class="stat"><div class="n">72</div><div class="l">Public funds (per period)</div></div>
      <div class="stat"><div class="n">3</div><div class="l">Monthly periods</div></div>
      <div class="stat"><div class="n">33</div><div class="l">Metric columns</div></div>
      <div class="stat"><div class="n">11</div><div class="l">Metrics per system</div></div>
    </div>
    <div class="actions">
      <a href="public-recon.html" class="primary">Open live demo &nbsp;&rsaquo;</a>
      <a href="index.html" class="secondary">&lsaquo; All dashboards</a>
    </div>
  </div>
</div>

<main>
<div class="toc">
  <strong>On this page:</strong>
  <a href="#why">Why it exists</a>
  <a href="#data">Data sources</a>
  <a href="#features">Salient features</a>
  <a href="#guide">How to use</a>
</div>

<section id="why">
  <h2><span class="num">01</span>Why this exists</h2>
  <p>Public-fund reporting is monthly, not quarterly, and the metrics that matter are different: instead of TVPI / DPI / capital calls, the reviewer cares about <strong>returns across time windows</strong> (MTD, YTD, FYTD, trailing 1Y, trailing 3Y) and <strong>dollar PnL contribution</strong> across the same windows.</p>
  <p>So the recon target shifts: not "do we agree on NAV?" but "do we agree on the return, and on the PnL it implies?" When MSCI and Backstop disagree by 30 bps on a fund's FYTD return, that's a real number &mdash; on a $200M position it can be $600K of PnL difference flowing into a board-level slide.</p>
  <p>The dashboard is the public-fund sibling of the private-recon dashboard above, with the same scatter explorer + column-picker pattern, retuned for monthly returns &amp; PnL.</p>
  <div class="callout">
    <strong>Concrete pain killed:</strong> Returns-recon used to mean copy-pasting columns from two Excel files side-by-side and eyeballing for differences. Now the disagreements are dots in the lower or upper triangle of the scatter, sortable in a table, with units that auto-switch between % and $M.
  </div>
</section>

<section id="data">
  <h2><span class="num">02</span>Data sources &amp; pipeline</h2>
  <table class="data-table">
    <thead><tr><th>Side</th><th>Source</th><th>Metrics captured</th></tr></thead>
    <tbody>
      <tr><td>MSCI</td><td>Performance Overview Export (xlsx)</td><td>Market Value + 5 return windows + 5 PnL windows = 11 metrics</td></tr>
      <tr><td>Backstop</td><td>Performance Report (xlsx)</td><td>Same 11 metrics, joined by vehicle ID</td></tr>
      <tr><td>PCAP</td><td>Monthly factsheets (PDF)</td><td>Same 11 metrics, extracted with Anthropic API + confidence scores</td></tr>
    </tbody>
  </table>
  <div class="callout" style="border-left-color:#16a34a;background:#dcfce7">
    <strong style="color:#166534">PCAP extraction is LLM-driven, same as the private recon.</strong>
    Monthly factsheet PDFs are read by Anthropic Claude and turned into structured JSON &mdash; market value plus every return and PnL window &mdash; with confidence scores per field. The equivalent vendor service for public-fund factsheet extraction typically runs <strong>$50k&ndash;$200k+ per year</strong> in subscription fees alone.
  </div>
  <p>Schema-wise this dashboard is a sibling of the private one but joins through a <code>vehicle</code> table (with explicit manager_name, sub_asset_class) instead of a <code>fund</code> table. The snapshot tables (<code>msci_snapshot</code>, <code>backstop_snapshot</code>, <code>pcap_extraction</code>) all store the same 11 metrics: <code>market_value</code> + <code>ret_mtd</code> / <code>ret_ytd</code> / <code>ret_fytd</code> / <code>ret_trail_1y</code> / <code>ret_trail_3y</code> + <code>pnl_mtd</code> / <code>pnl_ytd</code> / <code>pnl_fytd</code> / <code>pnl_trail_1y</code> / <code>pnl_trail_3y</code>.</p>
  <p>The status logic uses Market Value as the anchor (same as private) &mdash; a fund matches if MSCI MV and Backstop MV agree to within 5%. That's an opinionated choice: in practice if MV agrees, returns generally agree too, so MV is the right "is this the same thing?" signal even when the picked scatter metric is something else.</p>
</section>

<section id="features">
  <h2><span class="num">03</span>Salient features</h2>
  <div class="card-grid">
    {feat("&#x1F4CA;", "Scatter for any metric pair", "11 metric choices (MV + 5 returns + 5 PnLs), 3 system choices for each axis. The axes auto-format between $M (for MV / PnL) and % (for returns). Diagonal reference + colour legend.")}
    {feat("&#x1F39A;", "Heavy column picker", "33 metric columns + 5 static = 38 total. The picker opens from the toolbar; default view hides PnL columns, trailing-1Y/3Y returns, and PCAP entirely so you start with 16 visible columns.")}
    {feat("&#x1F4D0;", "Resizable columns under groups", "Same column-resizer JS as the private dashboard, but here it has to navigate a two-row header with grouped colspans &mdash; the resizer attaches grips to the leaf row so it works under the super-header.")}
    {feat("&#x1F4C5;", "Monthly period selector", "Three sample months (Jan / Feb / Mar 2026). The scatter, summary cards, and table re-render together.")}
    {feat("&#x1F50D;", "Filter by manager too", "Public funds have a manager column (BlackRock, Vanguard etc. in the production version &mdash; mountain-themed in the demo). Search by manager name or fund name in one filter field.")}
    {feat("&#x1F3F7;", "Same status semantics", "<span class=&quot;pill ok&quot;>Match</span> / <span class=&quot;pill warn&quot;>Variance</span> / <span class=&quot;pill bad&quot;>Mismatch</span> badges based on MV delta, identical to the private dashboard so the team has one mental model.")}
  </div>
</section>

<section id="guide">
  <h2><span class="num">04</span>How to use it</h2>
  <p class="sub">Demo URL: <a href="public-recon.html">public-recon.html</a>.</p>

  {step(1, "Land on the default view",
        "Same hero strip and toolbar as the private dashboard. The summary cards count funds and statuses for the picked period; below them is the scatter plot; below that the table.",
        img="pub-01-hero.png", caption="Public recon default view &mdash; cards, scatter, then table.")}

  {step(2, "Read the MV scatter",
        "Default scatter is MSCI Market Value (x) vs Backstop Market Value (y) in millions. Diagonal reference line; dots tinted by match status. Hover any dot for fund name and figures.",
        img="pub-02-scatter-mv.png", caption="Scatter on Market Value &mdash; diagonal alignment for matched funds.")}

  {step(3, "Switch to a return metric",
        "Pick FYTD Return from the Metric dropdown. The scatter rescales &mdash; axes are now labelled &quot;MSCI &mdash; FYTD Return&quot; and &quot;Backstop &mdash; FYTD Return&quot;, values formatted as percentages with two decimals. Tooltip values switch to % too.",
        img="pub-03-scatter-returns.png", caption="Scatter on FYTD Return &mdash; axes auto-format to %.")}

  {step(4, "Compare back-office sources",
        "Set X = Backstop, Y = PCAP, Metric = MV. This isolates back-office &harr; manager-statement gaps (independent of MSCI). Useful when you suspect a data-entry issue in the holdings system.",
        img="pub-08-scatter-3way.png", caption="Scatter on Backstop vs PCAP &mdash; isolates back-office to manager-statement gaps.")}

  {step(5, "Look at the default table",
        "Default visible columns: 4 static (Fund / Class / Sub-class / Manager) + Market Value + MTD / YTD / FYTD returns for MSCI and Backstop = 12 metric columns, 16 total. PnL and trailing-1Y/3Y are hidden; PCAP is hidden entirely.",
        img="pub-04-table-groups.png", caption="Default table view &mdash; clean monthly recon view.")}

  {step(6, "Open the column picker",
        "Click &quot;Columns&quot; on the right side of the toolbar. A panel opens with 38 checkboxes grouped under Identification, MSCI, Backstop, PCAP. Tick any combination; group colspans auto-recalculate so the super-headers always span the right number of cells.",
        img="pub-05-column-picker.png", caption="Column picker open &mdash; 38 options grouped by source system.")}

  {step(7, "Show every column",
        "Click &quot;Show all&quot; to expose all 33 metric columns at once. The table scrolls horizontally; column resizers still work; group super-headers still tint correctly. Useful when you need to drill into one row in full detail.",
        tip="The &quot;Reset to default&quot; button puts you back to the curated 16-column starting view.",
        img="pub-06-all-columns.png", caption="All 33 metric columns visible &mdash; full recon detail per fund.")}

  {step(8, "Filter by asset class or manager",
        "The Filter box matches against fund name, manager name, and asset class substring. The Asset class dropdown filters by exact class. Both are additive with each other and with the period selector.",
        img="pub-07-filtered.png", caption="Filter applied &mdash; scoped to one asset class.")}
</section>

<div class="footer-cta">
  <h3>Open the live demo</h3>
  <p>The same recon engine, retuned for monthly returns and PnL.</p>
  <a href="public-recon.html">Open Public Recon &rsaquo;</a>
</div>

</main>
"""
    return page_shell(f"Public Fund Recon &middot; Guide &middot; {BRAND}", body)


# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# Main
# â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

# ─────────────────────────────────────────────────────────────────────────────
# Dealflow Tracker guide
# ─────────────────────────────────────────────────────────────────────────────

def build_dealflow_guide() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Dashboard 5 of 6 &middot; Pipeline workflow &middot; FastAPI + SQLite</div>
    <h2>Dealflow Tracker</h2>
    <p class="lede">A purpose-built pipeline tool for the manager-research team: every prospective manager, every fund, every diligence task, every meeting, in one place. Replaces the &ldquo;Excel + email + people's memory&rdquo; sprawl that creeps in as the pipeline grows.</p>
    <div class="stats">
      <div class="stat"><div class="n">33</div><div class="l">Managers tracked</div></div>
      <div class="stat"><div class="n">9</div><div class="l">Active funds</div></div>
      <div class="stat"><div class="n">153</div><div class="l">Diligence tasks</div></div>
      <div class="stat"><div class="n">30</div><div class="l">Meetings on calendar</div></div>
    </div>
    <div class="actions">
      <a href="dealflow/index.html" class="primary">Open live demo &nbsp;&rsaquo;</a>
      <a href="index.html" class="secondary">&lsaquo; All dashboards</a>
    </div>
  </div>
</div>

<main>
<div class="toc">
  <strong>On this page:</strong>
  <a href="#why">Why it exists</a>
  <a href="#data">Data sources</a>
  <a href="#features">Salient features</a>
  <a href="#guide">How to use</a>
</div>

<section id="why">
  <h2><span class="num">01</span>Why this exists</h2>
  <p>Investment offices that allocate to external managers are constantly screening new ones. At any given time the team is talking to dozens of GPs at different stages: just-introduced, in diligence, contracts being negotiated, recently funded. The data lives everywhere &mdash; intro emails, Excel screening sheets, the head-of-research's memory, post-meeting notes in a shared drive. It's slow to onboard a new team member, easy to drop a manager mid-process, and impossible to answer &ldquo;what's our active pipeline?&rdquo; without a meeting.</p>
  <p>This tool gives the team a single, structured workspace for the whole pipeline. Every manager has a record. Every fund under a manager gets a Kanban board with the standard diligence phases. Every task has an owner, a due date, comments, and document attachments. Nothing falls through the cracks; everyone can see who's responsible.</p>
  <div class="callout">
    <strong>Concrete pain killed:</strong> &ldquo;What's the status of Manager X's fund III?&rdquo; used to require two emails or Teams chats with different people to triangulate. It's now a one-click drill from the pipeline to the fund's Kanban, with every open task and recent comment visible.
  </div>
</section>

<section id="data">
  <h2><span class="num">02</span>Data sources &amp; pipeline</h2>
  <p>Everything is local: a FastAPI app backed by SQLite. The schema is small and intentional.</p>
  <table class="data-table">
    <thead><tr><th>Table</th><th>Holds</th><th>Notes</th></tr></thead>
    <tbody>
      <tr><td><code>managers</code></td><td>One row per GP: status, geography, sectors, fundraise year, fund size, contact metadata</td><td>Seeded from a one-off CSV; new managers added via the UI</td></tr>
      <tr><td><code>funds</code></td><td>Funds under each manager: name, target close, fund type, strategy, geographic focus</td><td>Adding a fund auto-creates its phases and standard tasks</td></tr>
      <tr><td><code>phases</code></td><td>Per-fund phase rows: Screening, Diligence, Monitoring</td><td>Templated by <code>templates_data.py</code></td></tr>
      <tr><td><code>tasks</code></td><td>Diligence checklist items: title, status, assignee, due date</td><td>~17 standard tasks per fund (screening = 4, diligence = 9, monitoring = 4)</td></tr>
      <tr><td><code>task_comments</code></td><td>Comment threads on tasks</td><td>Author + timestamp + body</td></tr>
      <tr><td><code>task_documents</code></td><td>File attachments per task</td><td>Stored in <code>uploads/&lt;task_id&gt;/</code></td></tr>
      <tr><td><code>meetings</code></td><td>Scheduled manager / fund meetings: title, date-time, duration, location, tag, notes</td><td>Drives the calendar view; tagged Intro / Diligence / Update / IC Pre-read / Reference / GP visit</td></tr>
      <tr><td><code>meeting_attendees</code></td><td>Many-to-many: which team members are on which meeting</td><td>Each user's calendar can be filtered to &ldquo;my meetings only&rdquo;</td></tr>
      <tr><td><code>users</code></td><td>Team members for assignment + cookie-based identity</td><td>No passwords &mdash; just pick your name to identify yourself</td></tr>
    </tbody>
  </table>
  <p>Auth is intentionally lightweight: pick your name from a dropdown on first visit and it persists in a cookie. The app sits on the team's shared drive and is reached over the corporate VPN, so the security boundary is the network rather than the app. That said, members can open it from anywhere with VPN access, so future hardening (SSO via the corporate IdP, signed cookies tied to a directory user) is on the backlog &mdash; the current model trades login friction for adoption velocity in a small, trusted team.</p>
</section>

<section id="features">
  <h2><span class="num">03</span>Salient features</h2>
  <div class="card-grid">
    {feat("&#x1F4CB;", "Pipeline view with filters", "All managers in one ranked list. Filter by status, stage (Buyout / Growth), or actively-raising. KPI strip at top shows total managers, in-diligence count, currently raising, upcoming target closes.")}
    {feat("&#x1F504;", "Inline status updates", "Manager status (Not contacted &rarr; Intro &rarr; Diligence &rarr; IC &rarr; Funded &rarr; Passed) and individual task status (Not started / In Progress / Blocked / Done) are inline dropdowns &mdash; one click to update, no modal, no save button. KPI counters re-tally on every change.")}
    {feat("&#x1F5C2;", "Manager workspace", "Per-manager profile + funds list + metadata form. Edit status, geography, sectors, fund size, SFDR classification, HQ &mdash; all without leaving the page.")}
    {feat("&#x1F4CA;", "Fund Kanban board", "Three phase tabs (Screening / Diligence / Monitoring), tasks grouped by status. Add tasks, reassign, mark done, attach files, comment.")}
    {feat("&#x2705;", "Auto-templated diligence checklist", "Adding a fund pre-populates ~17 standard tasks from <code>templates_data.py</code> &mdash; Fund Strategy Overview, Management Background Check, GP Reference Calls, etc. Customize per fund as needed.")}
    {feat("&#x1F4C6;", "Calendar &amp; meeting scheduling", "Month-grid calendar of every scheduled meeting across the team: intro calls, GP visits, diligence sessions, IC pre-reads, reference calls. Click a day for the agenda; click a meeting to edit; one-click &ldquo;+ Add a meeting&rdquo; pre-fills the date.")}
    {feat("&#x1F465;", "Meeting attendees", "Each meeting carries a list of attendees from the team. Filter the calendar to &ldquo;my meetings only&rdquo; to see just your schedule, or &ldquo;all&rdquo; for the team-wide view.")}
    {feat("&#x1F4DD;", "Comments + document attachments", "Every task has a thread of comments and a list of uploaded files. Files are stored in <code>uploads/&lt;task_id&gt;/</code>; downloads stream through the FastAPI route.")}
    {feat("&#x1F4C8;", "Dashboard with fundraise calendar", "Aggregated view: pipeline by status chart, currently-raising list, upcoming target closes (next 6 months), by-stage breakdown. The view senior leaders open weekly.")}
    {feat("&#x1F464;", "&quot;My tasks&quot; view", "Per-user filter of open tasks assigned to you, plus an &quot;All open&quot; toggle for team-level review. Shows manager + fund context for each task so you can prioritize.")}
    {feat("&#x1F511;", "Cookie-based identity", "No passwords. Pick your name once; it persists in a cookie. Trades login security for zero-friction team adoption.")}
  </div>
</section>

<section id="guide">
  <h2><span class="num">04</span>How to use it</h2>
  <p class="sub">Demo URL: <a href="dealflow/index.html">dealflow/index.html</a>. The static demo is read-only &mdash; clicking edit / assign / comment in the live version mutates the SQLite DB.</p>

  {step(1, "Land on the pipeline",
        "Default view is the manager pipeline, ranked by status priority. Each row shows the manager name, status, stage, geography, fund count, and an indicator if they're actively raising.",
        img="deal-01-hero.png", caption="Pipeline view &mdash; every manager, ranked by status.")}

  {step(2, "Read the KPI strip",
        "Four cards at the top: total managers in pipeline, in-diligence count, currently-raising count, upcoming target closes (funds with a target close date in the table). These are computed live on every render.",
        tip="The numbers update immediately when you change a manager's status or add a new fund.",
        img="deal-02b-kpi.png", caption="KPI strip &mdash; four counts at a glance.")}

  {step(3, "Drill into a manager",
        "Click any manager name. You land on their profile page: metadata form (status, geography, sectors, fund size, etc.) at the top, list of their funds below.",
        img="deal-04-manager.png", caption="Manager workspace &mdash; metadata above, fund list below.")}

  {step(4, "Open a fund",
        "From the manager page, click into one of their funds. You get a Kanban-style workspace: three phase tabs (Screening / Diligence / Monitoring), tasks grouped by status under each.",
        img="deal-05-fund.png", caption="Fund workspace &mdash; Kanban phases with tasks per status.")}

  {step(5, "Open a task",
        "Click a task title. A detail page opens with: description, assignee dropdown, due-date picker, status selector, comment thread, and file upload. Editing any field saves immediately.",
        img="deal-07-task.png", caption="Task detail &mdash; description, owner, due date, comments, attachments.")}

  {step(6, "Check your queue",
        "Sidebar &rarr; My tasks. Shows every open task assigned to you across all managers + funds, with the manager and fund name as breadcrumbs so you have context. Toggle &quot;All open&quot; to see the team-wide queue.",
        img="deal-03-my-tasks.png", caption="My tasks &mdash; per-user filter with full context.")}

  {step(7, "Read the dashboard",
        "Sidebar &rarr; Dashboard. Aggregated view: pipeline by status (horizontal bar chart), currently-raising list, upcoming target closes table, by-stage breakdown. The view senior leadership opens weekly.",
        img="deal-02-dashboard.png", caption="Dashboard &mdash; pipeline mix + fundraise calendar.")}

  {step(8, "Open the calendar",
        "Sidebar &rarr; Calendar. Month-grid view of every scheduled meeting across the team &mdash; intro calls, GP visits, diligence sessions, IC pre-reads. Each day cell shows the meeting count and tag mix; the previous- and next-month arrows let you page forward and back.",
        tip="The scope dropdown toggles between &ldquo;All meetings&rdquo; and &ldquo;My meetings&rdquo; (filtered to the current user as an attendee).",
        img="deal-09-calendar.png", caption="Calendar &mdash; one cell per day, meetings counted and tagged.")}

  {step(9, "Drill into a single day",
        "Click any day cell. The right-hand pane fills with that day's agenda: each meeting's time, duration, location, tag, attendees, and a quick link to the linked manager or fund. From here you can edit any meeting or click &ldquo;+ Add a meeting&rdquo; to create a new one pre-filled with that date.",
        img="deal-10-day-panel.png", caption="Day panel &mdash; full agenda for the selected date.")}

  {step(10, "Schedule a new meeting",
        "From the day panel or the calendar header, click &ldquo;+ Add a meeting.&rdquo; The form has title, date-time, duration, location, tag, attendees, optional linked manager / fund, and notes. Save and it lands on the calendar instantly.",
        tip="If you arrive at the form from a day cell or a manager page, the relevant fields are pre-filled.",
        img="deal-12-meeting-new.png", caption="New meeting form &mdash; fields pre-fill from the originating context.")}

  {step(11, "Edit an existing meeting",
        "Click any meeting title from the day panel. The same form opens with the meeting's current values; change anything, save, deletes are also one click. The calendar and the manager / fund page both re-render with the new state.",
        img="deal-11-meeting-edit.png", caption="Meeting edit form &mdash; same fields, current values pre-filled.")}

  {step(12, "Inline status updates",
        "On the manager page, the Status dropdown updates immediately on change &mdash; no save button, no modal. Same pattern for individual task status (Not started / In Progress / Blocked / Done) on the fund's Kanban board. The KPI strip on the pipeline view re-counts on every change.",
        img="deal-13-status-update.png", caption="Inline status dropdown &mdash; one click, immediate save.")}

  {step(13, "Navigate via the sidebar",
        "Persistent left-side nav across every page: Pipeline / Dashboard / Calendar / My tasks / Switch user. The current user is shown at the bottom; click &quot;Switch user&quot; to clear the cookie and re-pick.",
        img="deal-08-sidebar.png", caption="Sidebar &mdash; navigation + current-user widget.")}
</section>

<div class="footer-cta">
  <h3>Open the live demo</h3>
  <p>33 managers, 9 funds, 153 tasks &mdash; all anonymized with mountain-themed names.</p>
  <a href="dealflow/index.html">Open Dealflow Tracker &rsaquo;</a>
</div>

</main>
"""
    return page_shell(f"Dealflow Tracker &middot; Guide &middot; {BRAND}", body)


# ─────────────────────────────────────────────────────────────────────────────
# Canoe Documents guide
# ─────────────────────────────────────────────────────────────────────────────

def build_canoe_guide() -> str:
    body = f"""
<div class="hero">
  <div class="hero-inner">
    <div class="eyebrow">Dashboard 6 of 6 &middot; API client &middot; Natural-language search</div>
    <h2>Canoe Documents</h2>
    <p class="lede">A natural-language and structured search layer over the team's Canoe document store, plus one-click batch downloads that arrive pre-organized into Fund / Year / DocType folders. Find every capital call, distribution notice, K-1, or audited statement in seconds.</p>
    <div class="stats">
      <div class="stat"><div class="n">90</div><div class="l">Funds tracked</div></div>
      <div class="stat"><div class="n">240</div><div class="l">Documents indexed</div></div>
      <div class="stat"><div class="n">5</div><div class="l">Asset classes</div></div>
      <div class="stat"><div class="n">10</div><div class="l">Document types</div></div>
    </div>
    <div class="actions">
      <a href="canoe/index.html" class="primary">Open live demo &nbsp;&rsaquo;</a>
      <a href="index.html" class="secondary">&lsaquo; All dashboards</a>
    </div>
  </div>
</div>

<main>
<div class="toc">
  <strong>On this page:</strong>
  <a href="#why">Why it exists</a>
  <a href="#data">Data sources</a>
  <a href="#features">Salient features</a>
  <a href="#guide">How to use</a>
</div>

<section id="why">
  <h2><span class="num">01</span>Why this exists</h2>
  <p>The team's fund documents &mdash; capital calls, distribution notices, K-1s, quarterly reports, audited financials &mdash; all flow into Canoe Intelligence (the document-management vendor). Canoe's own UI works, but it's optimized for one-document-at-a-time browsing. The team frequently needs to answer questions like &ldquo;pull every audited financial statement from 2024 across our buyout sleeve&rdquo; or &ldquo;download all Q1 capital calls from Stonehaven funds, organized by fund&rdquo; &mdash; and that's painful in the native UI.</p>
  <p>This tool wraps Canoe's REST API with two productivity layers: a natural-language search powered by Claude (so you can just type your question), and a structured filter panel for precision. Both feed the same result list, and the same Download button on top pulls whatever's currently filtered into a ZIP organized however you want.</p>
  <div class="callout">
    <strong>Concrete pain killed:</strong> Quarterly tax-document collection used to be a four-hour Canoe click-through. With this tool it's one search and one download &mdash; ~5 minutes &mdash; and the files arrive already in the folder structure the tax team uses.
  </div>
</section>

<section id="data">
  <h2><span class="num">02</span>Data sources &amp; pipeline</h2>
  <p>The backend is a thin Python wrapper that holds OAuth credentials in memory and proxies requests to <code>api.canoesoftware.com</code>. No local database &mdash; every query hits Canoe live.</p>
  <table class="data-table">
    <thead><tr><th>Source</th><th>Used for</th><th>Notes</th></tr></thead>
    <tbody>
      <tr><td>Canoe REST API</td><td>Funds, documents, entities, accounts, taxonomy, document types</td><td>OAuth2 client-credentials flow; pages cached in memory per backend lifecycle</td></tr>
      <tr><td>Anthropic Claude API</td><td>Natural-language &rarr; Canoe filter object</td><td>Structured-output prompt with prompt caching on the fund/entity catalog</td></tr>
      <tr><td>Performance Report PDF</td><td>Asset-class taxonomy</td><td>Re-parsed monthly via <code>/api/taxonomy/refresh</code></td></tr>
      <tr><td>Web Speech API</td><td>Multilingual voice transcription in the browser</td><td>Transcript cleaned up via Claude before submission</td></tr>
    </tbody>
  </table>
  <p>The asset-class taxonomy is parsed from the same monthly performance report PDF the Performance Dashboard reads &mdash; one source of truth for what an &ldquo;asset class&rdquo; means. Unmatched Canoe funds fall into an &ldquo;Other / Terminated&rdquo; bucket.</p>
  <p>The natural-language layer caches the fund and entity catalogs as part of the Claude prompt (Anthropic prompt caching) so repeated queries don't re-pay for the catalog tokens.</p>
</section>

<section id="features">
  <h2><span class="num">03</span>Salient features</h2>
  <div class="card-grid">
    {feat("&#x1F4AC;", "Natural-language search", "Type &ldquo;all capital calls from Stonehaven Group in Q1 2025&rdquo; and the dashboard parses your sentence into Canoe filter parameters via Claude. Filters auto-populate; results stream in.")}
    {feat("&#x1F3A4;", "Multilingual voice input", "Click the mic, speak in any of ~30 languages. The browser transcribes; Claude translates to English (preserving fund names verbatim); the cleaned text lands in the search box for you to review and run.")}
    {feat("&#x1F4CA;", "Asset-class donut + tree", "Portfolio breakdown by asset class (Public Equity, Hedged Strategies, etc.) shown as a clickable donut chart. Click a slice to filter the whole search.")}
    {feat("&#x1F50D;", "Structured filter panel", "When NL isn't enough: pick asset class, fund, document type, investor entity, account, date range, document status, fund-sponsor keyword. Multi-select where it makes sense.")}
    {feat("&#x2B07;&#xFE0F;", "Batch download with organize-on-the-fly", "Apply your filters, click Download &mdash; up to 1,000 documents come back as a ZIP organized by Fund / Year / DocType (or DocType / Year / Fund, or Account / Fund / Year).")}
    {feat("&#x1F4F0;", "Live activity feed + facts", "Five most recent uploads streaming across the top. A &ldquo;did you know&rdquo; carousel surfaces aggregate stats (top document type, deepest asset class, etc.).")}
    {feat("&#x26A1;", "Quick chips", "Top document types and your recent queries rendered as one-click chips so you don't have to retype common searches.")}
    {feat("&#x1F4C8;", "Per-fund stats on hover", "Hover any fund in the dropdown and a tooltip shows: total documents, breakdown by document type, most recent upload date.")}
  </div>
</section>

<section id="guide">
  <h2><span class="num">04</span>How to use it</h2>
  <p class="sub">Demo URL: <a href="canoe/index.html">canoe/index.html</a>. The demo uses 90 anonymized funds and 240 fake documents; downloads are disabled. The live app talks to <code>api.canoesoftware.com</code>.</p>

  {step(1, "Land on the dashboard",
        "Top of the page: hero with portfolio stats (funds / documents / asset classes). Below the hero: a &ldquo;did you know&rdquo; facts carousel cycling through aggregate insights. Both are computed live from the latest Canoe sync.",
        img="canoe-01-hero.png", caption="Landing view &mdash; hero stats and facts carousel.")}

  {step(2, "Read the portfolio breakdown",
        "Right side of the search area: a clickable donut chart of funds-by-asset-class. Click any slice to filter the search to only that asset class.",
        img="canoe-06-charts.png", caption="Asset-class donut and quick chips.")}

  {step(3, "Try a natural-language query",
        "Type any English question into the search box &mdash; &ldquo;capital calls from 2025,&rdquo; &ldquo;Stonehaven Q4 reports,&rdquo; &ldquo;all 2024 K-1s&rdquo;. Click Parse. Claude turns it into a Canoe filter object; the structured filter panel auto-populates so you can see what was understood.",
        tip="If something looks wrong, edit the filters by hand. NL is the on-ramp; structured filters are the source of truth.",
        img="canoe-05-nl-query.png", caption="Natural-language query parsed into filter parameters.")}

  {step(4, "Use the structured filter panel",
        "Below the search bar: a collapsible panel with explicit filters &mdash; asset class, fund, document type, investor entity, account, date range, status, fund sponsor. Multi-select where it makes sense.",
        img="canoe-02-filters.png", caption="Structured filter panel &mdash; precise control.")}

  {step(5, "Drill via the asset-class tree",
        "Sidebar tree: Asset Class &rarr; Sub-class &rarr; Funds. Click any node to filter the search to that scope. Useful for &ldquo;everything in Buyout this quarter.&rdquo;",
        img="canoe-04-asset-tree.png", caption="Asset class &rarr; sub-class &rarr; fund tree.")}

  {step(6, "Scan the results",
        "Below the filter panel: matched documents render as a list. Each row shows the document name, type badge, fund, data date, entity, and upload date. Counts at the top (&ldquo;50 shown &middot; ~240 total&rdquo;).",
        img="canoe-03-search-results.png", caption="Search results &mdash; per-doc metadata at a glance.")}

  {step(7, "Pick a download organization scheme",
        "Three schemes: Fund / Year / DocType (default), DocType / Year / Fund, Account / Fund / Year. Pick whatever matches the workflow of whoever's receiving the files.",
        tip="Tax team usually wants DocType / Year / Fund. Operations usually wants Fund / Year / DocType.")}

  {step(8, "Use voice input",
        "Click the mic icon next to the search bar. Speak in any of ~30 languages. The browser transcribes; Claude cleans it up and translates non-English to English (preserving fund names verbatim). The cleaned text lands in the search box for you to review.",
        tip="Useful when typing &mdash; the team has reviewers who prefer dictation for long queries.")}
</section>

<div class="footer-cta">
  <h3>Open the live demo</h3>
  <p>90 anonymized funds, 240 fake documents, full NL search + filter + chart pipeline.</p>
  <a href="canoe/index.html">Open Canoe Documents &rsaquo;</a>
</div>

</main>
"""
    return page_shell(f"Canoe Documents &middot; Guide &middot; {BRAND}", body)


def main():
    pages = [
        ("index.html",                build_landing()),
        ("performance-guide.html",    build_perf_guide()),
        ("signoffs-guide.html",       build_signoffs_guide()),
        ("private-recon-guide.html",  build_private_guide()),
        ("public-recon-guide.html",   build_public_guide()),
        ("dealflow-guide.html",       build_dealflow_guide()),
        ("canoe-guide.html",          build_canoe_guide()),
    ]
    for fname, html in pages:
        out = HERE / fname
        out.write_text(html, encoding="utf-8")
        print(f"  -> {fname:34} ({out.stat().st_size // 1024} KB)")
    print(f"\nDone. {len(pages)} pages written to {HERE}")


if __name__ == "__main__":
    main()
