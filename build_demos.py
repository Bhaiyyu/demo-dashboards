"""
build_demos.py
Generates anonymized, Netlify-ready demo HTML files for four internal dashboards.

Run from the "Demo Dashboards" folder:
    python build_demos.py
"""

import base64
import hashlib
import io
import json
import re
import sqlite3
import sys
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
# Brand assets — Blue Maple Foundation (fictional)
# ─────────────────────────────────────────────────────────────────────────────

# Stylised blue maple leaf — pure SVG, no external dependencies
MAPLE_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -52 100 104" aria-label="Blue Maple Foundation">
  <g>
    <rect x="-1.2" y="36" width="2.4" height="14" rx="1" fill="#1e3a8a"/>
    <path fill="#2563eb" stroke="#1e3a8a" stroke-width="1" stroke-linejoin="round"
          d="M0,-46
             L7,-26 L24,-30 L17,-13 L33,-6 L19,3 L37,12 L23,18 L28,36 L9,28 L0,42 L-9,28 L-28,36 L-23,18 L-37,12 L-19,3 L-33,-6 L-17,-13 L-24,-30 L-7,-26 Z"/>
  </g>
</svg>'''

MAPLE_DATA_URI = "data:image/svg+xml;base64," + base64.b64encode(MAPLE_SVG.encode("utf-8")).decode("ascii")

BRAND_NAME = "Blue Maple Foundation"
# Source-org identifiers used as REPLACEMENT-FROM strings against private input
# data (see scrub passes below). Filled in at the original author's environment;
# left as placeholders in this public copy.
SOURCE_ORG_NAME = "<SOURCE_ORG_NAME>"
SOURCE_ORG_INIT = "<SOURCE_ORG_INIT>"

# ─────────────────────────────────────────────────────────────────────────────
# Reusable: column resizer — drag the right edge of any <th> to resize.
# Re-attaches after DOM mutations so it survives the existing dashboards'
# render() re-paints. Idempotent (data-col-resizable guard).
# ─────────────────────────────────────────────────────────────────────────────

COL_RESIZER_JS = """
<style>
  th.col-resizable { position: relative; }
  th .col-grip {
    position: absolute; top: 0; right: -3px; width: 7px; height: 100%;
    cursor: col-resize; user-select: none; z-index: 5;
  }
  th .col-grip:hover, th .col-grip.dragging {
    background: rgba(29, 78, 216, 0.35);
  }
  body.col-resizing, body.col-resizing * { cursor: col-resize !important; user-select: none !important; }
</style>
<script>
(function attachColumnResizers() {
  function attach(table) {
    if (table.dataset.colResizable === '1') return;
    table.dataset.colResizable = '1';
    // Use the LAST header row so multi-row (grouped) headers attach grips to leaf columns.
    var headRows = table.tHead && table.tHead.rows;
    if (!headRows || !headRows.length) return;
    var ths = headRows[headRows.length - 1].cells;
    if (!ths || ths.length < 2) return;
    for (var i = 0; i < ths.length - 1; i++) (function(th){
      th.classList.add('col-resizable');
      if (!th.style.width) th.style.width = th.offsetWidth + 'px';
      var grip = document.createElement('span');
      grip.className = 'col-grip';
      th.appendChild(grip);
      grip.addEventListener('mousedown', function(e){
        e.preventDefault(); e.stopPropagation();
        var startX = e.clientX, startW = th.offsetWidth;
        grip.classList.add('dragging');
        document.body.classList.add('col-resizing');
        function onMove(ev){ th.style.width = Math.max(40, startW + ev.clientX - startX) + 'px'; }
        function onUp(){
          grip.classList.remove('dragging');
          document.body.classList.remove('col-resizing');
          document.removeEventListener('mousemove', onMove);
          document.removeEventListener('mouseup', onUp);
        }
        document.addEventListener('mousemove', onMove);
        document.addEventListener('mouseup', onUp);
      });
      // Double-click resets to auto width
      grip.addEventListener('dblclick', function(e){
        e.preventDefault(); e.stopPropagation();
        th.style.width = '';
      });
    })(ths[i]);
  }
  function attachAll(){ document.querySelectorAll('table').forEach(attach); }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', attachAll);
  } else {
    attachAll();
  }
  // Re-attach after dashboards re-render their tables
  try {
    new MutationObserver(function(){ attachAll(); }).observe(
      document.body, { childList: true, subtree: true }
    );
  } catch(e) {}
})();
</script>
"""

# ─────────────────────────────────────────────────────────────────────────────
# Reusable: scatter plot SVG renderer (used by private-recon)
# ─────────────────────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────────────────────
# Reusable: column-visibility picker
# Reads th[data-col] cells from the (last) header row, groups by data-sys,
# builds a checkbox panel, and toggles display:none on all data-col matches.
# Persists per-page in localStorage. Reset reverts to data-default-hidden hints.
# ─────────────────────────────────────────────────────────────────────────────

COL_PICKER_JS = r"""
<style>
  .col-picker { position: relative; display: inline-block; margin-left: 16px; }
  .col-picker summary { cursor: pointer; padding: 5px 10px; font-size: 12px;
    background: #fff; border: 1px solid #e3e6ec; border-radius: 5px; user-select: none;
    list-style: none; }
  .col-picker summary::-webkit-details-marker { display: none; }
  .col-picker summary::after { content: " ▾"; color: #6b7280; }
  .col-picker[open] summary::after { content: " ▴"; }
  .col-picker-panel { position: absolute; right: 0; top: calc(100% + 6px);
    background: #fff; border: 1px solid #e3e6ec; border-radius: 8px;
    box-shadow: 0 8px 24px rgba(0,0,0,.12); padding: 12px;
    z-index: 10; min-width: 360px; max-width: 600px;
    max-height: 70vh; overflow-y: auto; }
  .col-picker-actions { display: flex; gap: 6px; padding-bottom: 8px; margin-bottom: 8px;
    border-bottom: 1px solid #e5e7eb; }
  .col-picker-actions button { padding: 3px 9px; font-size: 11px; border-radius: 4px;
    border: 1px solid #cbd5e1; background: #f1f5f9; cursor: pointer; font-family: inherit; }
  .col-picker-actions button:hover { background: #e2e8f0; }
  .col-picker-group { margin-bottom: 8px; }
  .col-picker-group strong { font-size: 10px; text-transform: uppercase;
    letter-spacing: .08em; color: #6b7280; display: block; margin-bottom: 4px; }
  .col-picker-group label { display: inline-flex; align-items: center; gap: 4px;
    font-size: 12px; margin: 2px 12px 2px 0; cursor: pointer; }
  .col-picker-group input { cursor: pointer; }
</style>
<script>
(function setupColPicker(){
  function init(){
    var host = document.querySelector('.col-picker-host');
    if (!host) return;
    var table = document.querySelector('.tbl-wrap table');
    if (!table || !table.tHead) return;
    var headRows = table.tHead.rows;
    var leafRow = headRows[headRows.length - 1];
    var leafThs = [].slice.call(leafRow.cells).filter(function(t){ return t.dataset.col; });
    var groupRow = headRows.length > 1 ? headRows[0] : null;
    var groupThs = groupRow ? [].slice.call(groupRow.cells).filter(function(t){ return t.dataset.group; }) : [];

    var cols = leafThs.map(function(th){
      return {
        id: th.dataset.col,
        label: (th.textContent || '').trim(),
        sys: th.dataset.sys || 'meta',
        defaultHidden: th.dataset.defaultHidden === '1'
      };
    });
    var groupLabels = {};
    groupThs.forEach(function(g){ groupLabels[g.dataset.group] = (g.textContent || '').trim(); });
    groupLabels.meta = 'Identification';

    var bySys = {};
    cols.forEach(function(c){ (bySys[c.sys] = bySys[c.sys] || []).push(c); });

    var storageKey = 'cols-' + location.pathname.replace(/[^a-z0-9]/gi, '');
    var saved = {};
    try { saved = JSON.parse(localStorage.getItem(storageKey) || '{}') || {}; } catch(e){}
    var visibility = {};
    cols.forEach(function(c){
      visibility[c.id] = (saved[c.id] !== undefined) ? !!saved[c.id] : !c.defaultHidden;
    });

    function persist(){
      try { localStorage.setItem(storageKey, JSON.stringify(visibility)); } catch(e){}
    }
    function apply(){
      cols.forEach(function(c){
        var show = !!visibility[c.id];
        document.querySelectorAll('[data-col="' + c.id + '"]').forEach(function(el){
          el.style.display = show ? '' : 'none';
        });
      });
      groupThs.forEach(function(g){
        var sys = g.dataset.group;
        var n = (bySys[sys] || []).filter(function(c){ return visibility[c.id]; }).length;
        if (n === 0) { g.style.display = 'none'; }
        else { g.style.display = ''; g.colSpan = n; }
      });
      persist();
    }

    // Build UI
    var html = '<details class="col-picker">';
    html += '<summary>Columns</summary>';
    html += '<div class="col-picker-panel">';
    html += '<div class="col-picker-actions">';
    html += '<button type="button" data-act="show-all">Show all</button>';
    html += '<button type="button" data-act="hide-all">Hide all</button>';
    html += '<button type="button" data-act="reset">Reset to default</button>';
    html += '</div>';
    var ordered = Object.keys(bySys);
    ordered.sort(function(a,b){ return (a === 'meta' ? -1 : 1) - (b === 'meta' ? -1 : 1); });
    ordered.forEach(function(sys){
      html += '<div class="col-picker-group"><strong>' + (groupLabels[sys] || sys) + '</strong>';
      bySys[sys].forEach(function(c){
        html += '<label><input type="checkbox" data-toggle="' + c.id + '"' +
                (visibility[c.id] ? ' checked' : '') + '>' + c.label + '</label>';
      });
      html += '</div>';
    });
    html += '</div></details>';
    host.innerHTML = html;

    host.addEventListener('change', function(e){
      var id = e.target.dataset.toggle;
      if (!id) return;
      visibility[id] = e.target.checked;
      apply();
    });
    host.addEventListener('click', function(e){
      var act = e.target.dataset.act;
      if (!act) return;
      e.preventDefault();
      if (act === 'show-all') cols.forEach(function(c){ visibility[c.id] = true; });
      else if (act === 'hide-all') cols.forEach(function(c){ visibility[c.id] = false; });
      else if (act === 'reset') cols.forEach(function(c){ visibility[c.id] = !c.defaultHidden; });
      host.querySelectorAll('input[data-toggle]').forEach(function(i){
        i.checked = !!visibility[i.dataset.toggle];
      });
      apply();
    });
    apply();
    // Reapply when tbody re-renders
    try {
      new MutationObserver(function(){ apply(); }).observe(
        table.tBodies[0] || table, { childList: true });
    } catch(e){}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
</script>
"""

SCATTER_JS = r"""
function renderScatter(rows) {
  var svg = document.getElementById('scatter');
  if (!svg) return;
  var xSys = document.getElementById('sc-x').value;
  var ySys = document.getElementById('sc-y').value;
  var metricKey = document.getElementById('sc-metric').value;
  var metric = METRIC[metricKey];
  if (!metric) return;
  var xField = fieldOf(xSys, metricKey);
  var yField = fieldOf(ySys, metricKey);
  var titleEl = document.getElementById('scatter-title');
  if (titleEl) titleEl.textContent = SYS_LABEL[xSys] + ' vs ' + SYS_LABEL[ySys] + ' — ' + metric.label;

  var data = rows.filter(function(r){ return r[xField] != null && r[yField] != null; });
  if (!data.length) {
    svg.innerHTML = '<text x="400" y="160" text-anchor="middle" fill="#9ca3af" font-size="12">No paired ' +
                    SYS_LABEL[xSys] + ' / ' + SYS_LABEL[ySys] + ' data for this period</text>';
    return;
  }
  // fmt: "money" -> dollars in millions, "pct" -> ratio shown as %, "ratio" -> multiple "x"
  var fmt = metric.fmt || (metric.ratio ? 'ratio' : 'money');
  var scale, unit, deltaFloor;
  if (fmt === 'money')      { scale = 1e6; unit = ''; deltaFloor = 1; }
  else if (fmt === 'pct')   { scale = 0.01; unit = '%'; deltaFloor = 0.001; }
  else /* ratio */          { scale = 1;   unit = 'x'; deltaFloor = 0.01; }
  var fmtV = function(v){
    if (fmt === 'pct')   return v.toFixed(2);
    if (fmt === 'ratio') return v.toFixed(2);
    return v.toFixed(1);
  };

  var W = 800, H = 320, M = {l:60, r:24, t:22, b:46};
  var maxV = 0.01;
  data.forEach(function(r){
    var a = r[xField]/scale, b = r[yField]/scale;
    if (a > maxV) maxV = a; if (b > maxV) maxV = b;
  });
  var pow = Math.pow(10, Math.floor(Math.log10(maxV)));
  maxV = Math.ceil(maxV / pow) * pow;
  if (maxV <= 0) maxV = 1;
  function px(v){ return M.l + (v/maxV) * (W - M.l - M.r); }
  function py(v){ return H - M.b - (v/maxV) * (H - M.t - M.b); }
  var html = '';
  // diagonal y=x reference line
  html += '<line x1="' + px(0) + '" y1="' + py(0) + '" x2="' + px(maxV) + '" y2="' + py(maxV) +
          '" stroke="#94a3b8" stroke-width="1" stroke-dasharray="5 4"/>';
  // axes
  html += '<line x1="' + M.l + '" y1="' + (H-M.b) + '" x2="' + (W-M.r) + '" y2="' + (H-M.b) + '" stroke="#475569"/>';
  html += '<line x1="' + M.l + '" y1="' + (H-M.b) + '" x2="' + M.l + '" y2="' + M.t + '" stroke="#475569"/>';
  // axis labels
  html += '<text x="' + (W/2) + '" y="' + (H-10) + '" text-anchor="middle" font-size="11" fill="#374151" font-weight="600">' +
          SYS_LABEL[xSys] + ' — ' + metric.label + '</text>';
  html += '<text transform="rotate(-90 16 ' + (H/2) + ')" x="16" y="' + (H/2) + '" text-anchor="middle" font-size="11" fill="#374151" font-weight="600">' +
          SYS_LABEL[ySys] + ' — ' + metric.label + '</text>';
  // ticks
  for (var i = 0; i <= 4; i++) {
    var v = (maxV/4) * i;
    var tx = px(v), ty = py(v);
    html += '<line x1="' + tx + '" y1="' + (H-M.b) + '" x2="' + tx + '" y2="' + (H-M.b+5) + '" stroke="#475569"/>';
    html += '<text x="' + tx + '" y="' + (H-M.b+18) + '" text-anchor="middle" font-size="10" fill="#6b7280">' + fmtV(v) + '</text>';
    if (i > 0) {
      html += '<line x1="' + (M.l-5) + '" y1="' + ty + '" x2="' + M.l + '" y2="' + ty + '" stroke="#475569"/>';
      html += '<text x="' + (M.l-8) + '" y="' + (ty+3) + '" text-anchor="end" font-size="10" fill="#6b7280">' + fmtV(v) + '</text>';
      html += '<line x1="' + M.l + '" y1="' + ty + '" x2="' + (W-M.r) + '" y2="' + ty + '" stroke="#e2e8f0"/>';
    }
  }
  // points
  data.forEach(function(r){
    var xv = r[xField]/scale, yv = r[yField]/scale;
    var denom = Math.max(Math.abs(r[xField]), deltaFloor);
    var delta = Math.abs(r[xField] - r[yField]) / denom;
    var color = delta <= 0.05 ? '#16a34a' : (delta <= 0.20 ? '#d97706' : '#dc2626');
    html += '<circle cx="' + px(xv) + '" cy="' + py(yv) + '" r="4" fill="' + color +
            '" fill-opacity="0.55" stroke="' + color + '" stroke-width="1">' +
            '<title>' + r.fund_name + '\n' + SYS_LABEL[xSys] + ': ' + fmtV(xv) + unit +
            '\n' + SYS_LABEL[ySys] + ': ' + fmtV(yv) + unit + '</title></circle>';
  });
  // legend
  var lx = W - 165, ly = 30;
  html += '<g font-size="10" fill="#374151">';
  html += '<circle cx="' + lx + '" cy="' + ly + '" r="4" fill="#16a34a" fill-opacity="0.55" stroke="#16a34a"/>';
  html += '<text x="' + (lx+10) + '" y="' + (ly+3) + '">Match (≤ 5%)</text>';
  html += '<circle cx="' + lx + '" cy="' + (ly+16) + '" r="4" fill="#d97706" fill-opacity="0.55" stroke="#d97706"/>';
  html += '<text x="' + (lx+10) + '" y="' + (ly+19) + '">Variance (5–20%)</text>';
  html += '<circle cx="' + lx + '" cy="' + (ly+32) + '" r="4" fill="#dc2626" fill-opacity="0.55" stroke="#dc2626"/>';
  html += '<text x="' + (lx+10) + '" y="' + (ly+35) + '">Mismatch (&gt; 20%)</text>';
  html += '</g>';
  svg.innerHTML = html;
}
"""

# Force UTF-8 stdout so print() works on Windows regardless of code-page
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = Path(__file__).parent
ROOT = HERE.parent

PERF_HTML  = ROOT / "Performance Report" / "dashboard_static.html"
RECON_HTML = ROOT / "Recon Dashboard"    / "dashboard.html"
SIGN_JS    = ROOT / "Recon Dashboard"    / "signoffs.js"
PRIVATE_DB = ROOT / "Private Recon"      / "recon_app" / "data" / "recon.sqlite"
PUBLIC_DB  = ROOT / "Public Recon"       / "recon_app" / "data" / "recon.sqlite"

# ─────────────────────────────────────────────────────────────────────────────
# Anonymization primitives
# ─────────────────────────────────────────────────────────────────────────────

_PREFIXES = [
    "Alpine","Summit","Ridge","Peak","Glacier","Canyon","Cascade","Crest",
    "Highland","Mesa","Plateau","Ridgeline","Granite","Bluff","Butte",
    "Fell","Glen","Knoll","Pike","Tor","Cairn","Gorge","Ledge","Moraine",
    "Notch","Pass","Saddle","Slope","Spur","Timberline","Snowcap",
    "Ironwood","Pinecrest","Rockwall","Rimrock","Hawkridge","Eaglecrest",
    "Dunmore","Glencoe","Strathmore","Windermere","Northpeak","Southridge",
    "Westfall","Eastcliff","Stonehaven","Riverstone","Ferndale","Cedarbrook",
    "Maplecrest","Clearwater","Braemar","Stonebridge","Creekside","Cliffside",
    "Pinewood","Oakridge","Midrange","Lakeside","Tundra","Braddock",
    "Harrowgate","Keswick","Ellsworth","Waverly","Ashford","Dunbarton",
    "Penrose","Ravensworth","Halcyon","Meridian","Foxhaven","Thorngate",
]

_TYPES = [
    "Capital","Partners","Equity","Ventures","Investments","Advisors",
    "Asset Management","Growth Fund","Opportunities","Credit","Strategies",
    "Holdings","Group","Management","Infrastructure","Private Equity",
    "Capital Partners","Growth Partners","Fund","Capital Group",
    "Investment Partners","Capital Management","Associates",
]

_ROMAN = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII"]

_cache: dict[str, str] = {}


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest()[:16], 16)


def aname(real: str) -> str:
    """Deterministic mountain/geography replacement for any real fund/manager name."""
    if not real:
        return real
    if real in _cache:
        return _cache[real]
    h = _h(real)
    prefix = _PREFIXES[h % len(_PREFIXES)]
    ftype  = _TYPES[(h >> 10) % len(_TYPES)]
    if re.search(r'\b(I{1,3}V?|VI{0,3}|IX|X[IVXLC]*|[2-9]\d*)\b', real):
        rom = _ROMAN[(h >> 4) % len(_ROMAN)]
        result = f"{prefix} {ftype} {rom}"
    else:
        result = f"{prefix} {ftype}"
    _cache[real] = result
    return result


def ajitter(v: float, salt: str) -> float:
    """Shift v by +/-5-15%, deterministically seeded by salt."""
    h = _h(salt)
    factor = 0.85 + (h % 100_000) / 333_333  # 0.85 .. 1.15
    return v * factor


_NUMRE = re.compile(r'^\(?(\$)?([\d,]+\.?\d*)(x|%)?\)?$')


def anumstr(s: str, salt: str) -> str:
    """Jitter a formatted number string: '$154.8', '7.6%', '(5.0%)', '1.4x'."""
    if not s or s in ("-", "–", "—", "N/A", "NA", ""):
        return s
    neg = s.startswith("(") and s.endswith(")")
    inner = s.strip("()")
    m = _NUMRE.match(inner)
    if not m:
        return s
    dollar = m.group(1) or ""
    raw    = m.group(2).replace(",", "")
    suffix = m.group(3) or ""
    try:
        v = float(raw)
    except ValueError:
        return s
    jv = abs(ajitter(v, salt))
    if suffix == "%":
        out = f"{jv:.1f}%"
    elif suffix == "x":
        out = f"{jv:.2f}x"
    elif dollar:
        out = f"${jv:,.1f}" if jv >= 1_000 else f"${jv:.1f}"
    else:
        dp = len(raw.split(".")[-1]) if "." in raw else 0
        out = f"{jv:.{dp}f}"
    return f"({out})" if neg else out


# Owner aliases — common first names. Used for the signoff dashboard's "owner" field
# and a wider pool for the dropdown.
_OWNER = {"<OWNER_1>": "Michael", "<OWNER_2>": "Jim", "Unassigned": "Unassigned"}
_OWNER_POOL = ["Unassigned", "Michael", "Jim", "Pam", "Dwight", "Andy"]


# ─────────────────────────────────────────────────────────────────────────────
# JSON extraction helper  (handles "const NAME         = <json>;")
# ─────────────────────────────────────────────────────────────────────────────

def xconst(html: str, name: str):
    """Extract 'const NAME = <json>;' (allows variable whitespace) -> (obj, start, end)."""
    pat = re.compile(r'const ' + re.escape(name) + r'\s*=\s*')
    m = pat.search(html)
    if not m:
        raise ValueError(f"const {name} not found")
    start = m.end()
    obj, end = json.JSONDecoder().raw_decode(html, start)
    return obj, start, end


# ─────────────────────────────────────────────────────────────────────────────
# 1. Performance Report
# ─────────────────────────────────────────────────────────────────────────────

_STRUCTURAL = {
    "Public Equity","Hedged Strategies","Credit & Fixed Income","Fixed Income",
    "Private Investments","Private Assets","Liquidating","Liquidating Managers",
    "LTP Total (100% of NAV)","LTP-ex-privates (~76%)","Total LTP","Cash",
    "U.S. Equity","Global Equity","EM Equity","International Equity","Buyout",
    "Growth","Growth Equity","Opportunistic","Real Assets","Venture","Cash in Transit",
    "US Equity","Private","Fixed Income +Cash","Public Equity (current managers)",
    "Hedged Strategies (current managers)","Credit & Fixed Income (current managers)",
    "LTP - ex - cash","LTP - ex - privates/cash","LTP - ex - cash (99% of NAV)",
    "Total LTP (Including Terminated Investments)","Public Assets",
    "public","private","manager","asset_class","sub_class","bench","total","subtotal",
    "rollup","MSCI ACWI","Russell 3000","S&P 500","Bloomberg Aggregate",
    "HFRI","Cambridge Associates","Burgiss","Preqin","MSCI World","MSCI EM",
    "MSCI ACWI ex-US","Bloomberg US Agg","HFRI Fund Weighted",
}

_mgr: set[str] = set()


def _collect_mgr(snap: dict) -> None:
    for month_data in snap.values():
        for run_data in month_data.values():
            if isinstance(run_data, dict):
                for nm in run_data.get("manager_index", {}).keys():
                    _mgr.add(nm)


def _ap(v, path: str = ""):
    """Recursively anonymize a Performance Report JSON value."""
    if isinstance(v, dict):
        out = {}
        for k, val in v.items():
            new_key = aname(k) if k in _mgr else k
            child = f"{path}.{k}" if path else k
            new_val = _ap(val, child)
            if k == "name" and isinstance(val, str) and val in _mgr:
                new_val = aname(val)
            out[new_key] = new_val
        return out
    elif isinstance(v, list):
        return [_ap(item, path) for item in v]
    elif isinstance(v, float):
        return round(ajitter(v, path + str(v)), 6)
    elif isinstance(v, str):
        if v in _mgr:
            return aname(v)
        if v in _STRUCTURAL:
            return v
        return anumstr(v, path + v)
    return v  # int, bool, None


def build_perf() -> None:
    print("\n[1/4] Performance Report demo")
    if not PERF_HTML.exists():
        print("  SKIP -- dashboard_static.html not found.")
        print("  Run: python build_dashboard.py --static   (in Performance Report/)")
        return

    html = PERF_HTML.read_text(encoding="utf-8")

    try:
        snap, _, _ = xconst(html, "SNAPSHOTS")
        _collect_mgr(snap)
    except Exception as e:
        print(f"  ERROR parsing SNAPSHOTS: {e}")
        return

    try:
        hist, _, _ = xconst(html, "MANAGER_HISTORY")
        for k in hist:
            if k not in _STRUCTURAL:
                _mgr.add(k)
    except Exception:
        pass

    print(f"  Manager names found: {len(_mgr)}")

    for cname in ("SNAPSHOTS", "MANAGER_HISTORY", "MANAGER_ALIASES",
                  "LTP_TRENDS", "SNAPSHOT_INDEX"):
        try:
            obj, s, e = xconst(html, cname)
            anon = _ap(obj, cname)
            html = html[:s] + json.dumps(anon, ensure_ascii=False, allow_nan=False) + html[e:]
            print(f"  [OK] {cname}")
        except Exception as ex:
            print(f"  [--] {cname}: {ex}")

    # Clear data that contains CIK/BNY account numbers and holding names — too granular to anonymize
    for cname in ("IDS_MAP", "CRM_MAP"):
        try:
            _, s, e = xconst(html, cname)
            html = html[:s] + "{}" + html[e:]
        except Exception:
            pass

    # Final sweep: replace any manager name that survived the JSON walk
    # (e.g. malformed PDF row labels that prefix a manager name + numbers)
    if _mgr:
        sorted_mgrs = sorted(_mgr, key=len, reverse=True)  # longest match first
        sweep_re = re.compile("|".join(re.escape(n) for n in sorted_mgrs))
        html = sweep_re.sub(lambda m: aname(m.group(0)), html)
        print("  [OK] final name sweep")

    html = html.replace(">LTP Performance Report Dashboard<", ">Blue Maple Foundation &middot; Performance Demo<")
    html = html.replace("<title>LTP Performance Report Dashboard</title>",
                        f"<title>{BRAND_NAME} &middot; Performance Demo</title>")
    html = html.replace("view-only SharePoint build", f"{BRAND_NAME} &middot; anonymized demo")
    html = re.sub(r'(?<!\w)LTP(?!\w)', "Portfolio", html)
    html = html.replace(f"end of {SOURCE_ORG_INIT} fiscal year", "end of fiscal year")
    html = html.replace(f"{SOURCE_ORG_INIT} Investment Research", "Blue Maple CRM")

    # Replace embedded source-org logo (base64 data URI) with our blue maple leaf
    html = re.sub(
        r'src="data:image/svg\+xml;base64,[A-Za-z0-9+/=]+"',
        f'src="{MAPLE_DATA_URI}"',
        html,
        count=1,
    )

    # Inject column resizer just before </body>
    html = html.replace("</body>", COL_RESIZER_JS + "</body>", 1)

    out = HERE / "performance.html"
    out.write_text(html, encoding="utf-8")
    print(f"  -> performance.html  ({out.stat().st_size // 1024} KB)")


# ─────────────────────────────────────────────────────────────────────────────
# 2. Recon Sign-offs
# ─────────────────────────────────────────────────────────────────────────────

def _anon_recon_node(node: dict, mgr_names: set) -> dict:
    """Walk the Recon Dashboard DATA tree. Rename manager labels; jitter numbers."""
    kind = node.get("kind", "")
    out  = dict(node)

    if kind not in ("ac", "sub"):
        # Manager leaf: rename label + manager fields in excel/pdf lists
        label = node.get("label", "")
        if label:
            out["label"] = aname(label)
            mgr_names.add(label)
        for side in ("excel", "pdf"):
            rows = node.get(side, [])
            out[side] = [
                {**r, "manager": aname(r["manager"])} if "manager" in r else r
                for r in rows
            ]

    # Jitter numeric metric values (applies to both structural and leaf nodes)
    if "metrics" in node:
        anon_metrics = {}
        lbl = out.get("label", node.get("label", ""))
        for mk, mv in node["metrics"].items():
            anon_mv = dict(mv)
            for field in ("excel", "pdf", "delta", "effective_delta", "tolerance"):
                fv = mv.get(field)
                if isinstance(fv, (int, float)):
                    anon_mv[field] = ajitter(float(fv), mk + field + lbl)
            anon_metrics[mk] = anon_mv
        out["metrics"] = anon_metrics

    if "children" in node:
        out["children"] = [_anon_recon_node(c, mgr_names) for c in node["children"]]

    return out


def build_signoffs() -> None:
    print("\n[2/4] Recon Sign-offs demo")
    if not RECON_HTML.exists():
        print("  SKIP -- dashboard.html not found.")
        print("  Run: python build_dashboard.py   (in Recon Dashboard/)")
        return

    html = RECON_HTML.read_text(encoding="utf-8")
    mgr_names: set = set()

    try:
        tree, s, e = xconst(html, "DATA")
        anon_acs = [_anon_recon_node(ac, mgr_names) for ac in tree.get("asset_classes", [])]
        anon_total: dict = {}
        for mk, mv in tree.get("total", {}).items():
            anon_mv = dict(mv)
            for field in ("excel", "pdf", "delta", "effective_delta", "tolerance"):
                fv = mv.get(field)
                if isinstance(fv, (int, float)):
                    anon_mv[field] = ajitter(float(fv), mk + field + "total")
            anon_total[mk] = anon_mv
        anon_tree = {"asset_classes": anon_acs, "total": anon_total}
        html = html[:s] + json.dumps(anon_tree, ensure_ascii=False, allow_nan=False) + html[e:]
        print(f"  [OK] DATA ({len(mgr_names)} manager leaves anonymized)")
    except Exception as ex:
        print(f"  ERROR parsing DATA: {ex}")
        return

    if SIGN_JS.exists():
        raw = SIGN_JS.read_text(encoding="utf-8")
        m = re.search(r'var SHARED_SIGNOFFS\s*=\s*', raw)
        if m:
            try:
                sobj, _ = json.JSONDecoder().raw_decode(raw, m.end())
                anon_signoffs: dict = {}
                for key, val in sobj.items():
                    parts = key.split("||")
                    new_key = "||".join(parts[:2] + [aname(parts[2])]) if len(parts) == 3 else key
                    anon_val = dict(val)
                    anon_val["owner"] = _OWNER.get(val.get("owner", ""), val.get("owner", ""))
                    if anon_val.get("notes"):
                        notes = anon_val["notes"]
                        for real, fake in _OWNER.items():
                            notes = re.sub(re.escape(real), fake, notes, flags=re.IGNORECASE)
                        anon_val["notes"] = notes
                    if val.get("signedDeltas"):
                        anon_val["signedDeltas"] = {
                            dk: ajitter(float(dv), key + dk) if isinstance(dv, (int, float)) else dv
                            for dk, dv in val["signedDeltas"].items()
                        }
                    anon_signoffs[new_key] = anon_val

                inline = (
                    "<script>\nvar SHARED_SIGNOFFS = "
                    + json.dumps(anon_signoffs, ensure_ascii=False)
                    + ";\n</script>"
                )
                # Replace ONLY the real <script src="signoffs.js"></script> tag.
                # (A second occurrence exists inside a JS comment — must not be touched.)
                html, n = re.subn(
                    r'<script src="signoffs\.js"></script>',
                    lambda _m: inline,
                    html,
                    count=1,
                )
                print(f"  [OK] signoffs.js inlined and anonymized ({n} script tag replaced)")
            except Exception as ex:
                print(f"  [--] signoffs.js: {ex}")
    else:
        print("  [--] signoffs.js not found, skipping")

    html = html.replace("<title>Performance Reconciliation Dashboard</title>",
                        f"<title>{BRAND_NAME} &middot; Recon Sign-offs</title>")
    html = html.replace("<h1>Performance Reconciliation Dashboard</h1>",
                        f"<h1>{BRAND_NAME} &middot; Recon Sign-offs</h1>")
    # Scrub org name from hero subtitle
    html = html.replace(f"LTP &mdash; {SOURCE_ORG_NAME}", BRAND_NAME)
    html = html.replace(f'alt="{SOURCE_ORG_NAME}"', f'alt="{BRAND_NAME}"')
    # Replace the external logo <img> with our inline blue maple leaf SVG
    maple_inline = (
        '<span class="hero-logo" style="display:inline-flex;align-items:center;'
        'justify-content:center;height:48px;width:48px;flex-shrink:0">'
        + MAPLE_SVG.replace('<svg ', '<svg style="height:100%;width:100%" ')
        + '</span>'
    )
    html = re.sub(r'<img[^>]*class="hero-logo"[^>]*>', maple_inline, html)
    # Replace hardcoded OWNERS array (contains real person names)
    html = re.sub(
        r'const OWNERS\s*=\s*\[.*?\];',
        'const OWNERS = ' + json.dumps(_OWNER_POOL) + ';',
        html,
    )

    # Inject column resizer just before </body>
    html = html.replace("</body>", COL_RESIZER_JS + "</body>", 1)

    out = HERE / "signoffs.html"
    out.write_text(html, encoding="utf-8")
    print(f"  -> signoffs.html  ({out.stat().st_size // 1024} KB)")


# ─────────────────────────────────────────────────────────────────────────────
# 3. Private Recon  (schema: fund, msci_snapshot, backstop_snapshot)
# ─────────────────────────────────────────────────────────────────────────────

_PRIVATE_SQL = """
SELECT
    f.fund_name,
    COALESCE(f.asset_class, '')   AS asset_class,
    COALESCE(f.vintage_year, '')  AS vintage_year,
    COALESCE(f.currency, 'USD')   AS currency,
    p.as_of,
    p.label AS period_label,
    -- MSCI side
    m.commitment          AS msci_commitment,
    m.unfunded            AS msci_unfunded,
    m.paid_in_si          AS msci_paid_in,
    m.distributions_si    AS msci_distributions,
    m.reported_valuation  AS msci_nav,
    m.tvpi                AS msci_tvpi,
    m.dpi                 AS msci_dpi,
    -- Backstop side
    b.commitment          AS bs_commitment,
    b.unfunded            AS bs_unfunded,
    b.paid_in_si          AS bs_paid_in,
    b.distributions_si    AS bs_distributions,
    b.ending_nav          AS bs_nav,
    b.tvpi                AS bs_tvpi,
    b.dpi                 AS bs_dpi,
    -- PCAP (PDF extraction) side
    pe.commitment         AS pcap_commitment,
    pe.unfunded           AS pcap_unfunded,
    pe.paid_in_si         AS pcap_paid_in,
    pe.distributions_si   AS pcap_distributions,
    pe.ending_nav         AS pcap_nav,
    pe.tvpi               AS pcap_tvpi,
    pe.dpi                AS pcap_dpi
FROM fund f
CROSS JOIN period p
LEFT JOIN msci_snapshot    m  ON m.fund_id   = f.id AND m.period_id  = p.id
LEFT JOIN backstop_snapshot b  ON b.fund_id   = f.id AND b.period_id  = p.id
LEFT JOIN mapping           mp ON mp.fund_id  = f.id AND mp.period_id = p.id
LEFT JOIN pdf               pf ON pf.id = mp.primary_pdf_id
LEFT JOIN pdf_extraction    pe ON pe.pdf_id   = pf.id
WHERE (m.fund_id IS NOT NULL OR b.fund_id IS NOT NULL)
ORDER BY p.as_of, f.asset_class, f.fund_name
"""

# ─────────────────────────────────────────────────────────────────────────────
# 4. Public Recon  (different schema: vehicle, msci/backstop_snapshot by vehicle_id)
# ─────────────────────────────────────────────────────────────────────────────

_PUBLIC_SQL = """
SELECT
    v.fund_name,
    COALESCE(v.asset_class, '')     AS asset_class,
    COALESCE(v.sub_asset_class, '') AS sub_asset_class,
    COALESCE(v.manager_name, '')    AS manager_name,
    p.as_of,
    p.label AS period_label,
    -- MSCI
    m.market_value   AS msci_market_value,
    m.ret_mtd        AS msci_ret_mtd,
    m.ret_ytd        AS msci_ret_ytd,
    m.ret_fytd       AS msci_ret_fytd,
    m.ret_trail_1y   AS msci_ret_trail_1y,
    m.ret_trail_3y   AS msci_ret_trail_3y,
    m.pnl_mtd        AS msci_pnl_mtd,
    m.pnl_ytd        AS msci_pnl_ytd,
    m.pnl_fytd       AS msci_pnl_fytd,
    m.pnl_trail_1y   AS msci_pnl_trail_1y,
    m.pnl_trail_3y   AS msci_pnl_trail_3y,
    -- Backstop
    b.market_value   AS bs_market_value,
    b.ret_mtd        AS bs_ret_mtd,
    b.ret_ytd        AS bs_ret_ytd,
    b.ret_fytd       AS bs_ret_fytd,
    b.ret_trail_1y   AS bs_ret_trail_1y,
    b.ret_trail_3y   AS bs_ret_trail_3y,
    b.pnl_mtd        AS bs_pnl_mtd,
    b.pnl_ytd        AS bs_pnl_ytd,
    b.pnl_fytd       AS bs_pnl_fytd,
    b.pnl_trail_1y   AS bs_pnl_trail_1y,
    b.pnl_trail_3y   AS bs_pnl_trail_3y,
    -- PCAP (PDF extraction)
    pe.market_value  AS pcap_market_value,
    pe.ret_mtd       AS pcap_ret_mtd,
    pe.ret_ytd       AS pcap_ret_ytd,
    pe.ret_fytd      AS pcap_ret_fytd,
    pe.ret_trail_1y  AS pcap_ret_trail_1y,
    pe.ret_trail_3y  AS pcap_ret_trail_3y,
    pe.pnl_mtd       AS pcap_pnl_mtd,
    pe.pnl_ytd       AS pcap_pnl_ytd,
    pe.pnl_fytd      AS pcap_pnl_fytd,
    pe.pnl_trail_1y  AS pcap_pnl_trail_1y,
    pe.pnl_trail_3y  AS pcap_pnl_trail_3y
FROM vehicle v
CROSS JOIN period p
LEFT JOIN msci_snapshot     m  ON m.vehicle_id = v.id AND m.period_id = p.id
LEFT JOIN backstop_snapshot b  ON b.vehicle_id = v.id AND b.period_id = p.id
LEFT JOIN mapping           mp ON mp.vehicle_id = v.id AND mp.period_id = p.id
LEFT JOIN pdf               pf ON pf.id = mp.primary_pdf_id
LEFT JOIN pcap_extraction   pe ON pe.pdf_id = pf.id
WHERE (m.vehicle_id IS NOT NULL OR b.vehicle_id IS NOT NULL)
ORDER BY p.as_of, v.asset_class, v.fund_name
"""


def _query(db_path: Path, sql: str) -> list[dict]:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    rows = con.execute(sql).fetchall()
    con.close()
    return [dict(r) for r in rows]


def _anon_rows(rows: list[dict], num_fields: list[str]) -> list[dict]:
    out = []
    for r in rows:
        salt = r["fund_name"]
        ar = dict(r)
        ar["fund_name"] = aname(r["fund_name"])
        if "manager_name" in r and r["manager_name"]:
            ar["manager_name"] = aname(r["manager_name"])
        for field in num_fields:
            v = r.get(field)
            if v is not None:
                try:
                    ar[field] = round(ajitter(float(v), salt + field), 6)
                except (TypeError, ValueError):
                    pass
        out.append(ar)
    return out


def _private_recon_html(title: str, subtitle: str, rows: list[dict]) -> str:
    periods    = sorted({r["as_of"] for r in rows})
    rows_js    = json.dumps(rows, ensure_ascii=False, allow_nan=False)
    periods_js = json.dumps(periods, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  :root{{--bg:#f7f8fa;--card:#fff;--border:#e3e6ec;--text:#1f2937;
    --muted:#6b7280;--ok:#16a34a;--warn:#d97706;--alert:#dc2626;
    --green:#1d4ed8;--green-dk:#1e3a8a;--green-lt:#dbeafe;--row-hover:#f1f5f9}}
  *,*::before,*::after{{box-sizing:border-box}}
  html,body{{margin:0;padding:0;background:var(--bg);color:var(--text);
    font-family:-apple-system,'Inter',Segoe UI,Roboto,sans-serif;font-size:13px}}
  .hero{{min-height:84px;background:linear-gradient(135deg,#0b1e54,#1d4ed8);
    display:flex;align-items:center;padding:14px 24px;gap:16px}}
  .hero-logo{{display:inline-flex;align-items:center;justify-content:center;
    height:48px;width:48px;flex-shrink:0;
    filter:drop-shadow(0 1px 3px rgba(0,0,0,.3))}}
  .hero-logo svg{{height:100%;width:100%}}
  .hero-text{{display:flex;flex-direction:column;gap:2px}}
  .hero-text .brand{{color:#bfdbfe;font-size:10px;font-weight:700;letter-spacing:.16em;
    text-transform:uppercase}}
  .hero h1{{color:#fff;font-size:18px;font-weight:700;margin:0}}
  .hero .sub{{color:rgba(255,255,255,.75);font-size:12px;margin-left:auto;text-align:right}}
  .toolbar{{display:flex;align-items:center;gap:12px;padding:12px 16px;
    background:var(--card);border-bottom:1px solid var(--border)}}
  label{{font-size:11px;font-weight:600;color:var(--muted);
    text-transform:uppercase;letter-spacing:.05em}}
  select,input{{border:1px solid var(--border);border-radius:5px;padding:5px 9px;
    font-size:13px;font-family:inherit;color:var(--text);background:#fff}}
  select:focus,input:focus{{outline:2px solid var(--green);outline-offset:1px;border-color:transparent}}
  .cards{{display:flex;gap:12px;padding:12px 16px}}
  .card{{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:12px 18px;min-width:130px}}
  .card .num{{font-size:22px;font-weight:700;color:var(--green)}}
  .card .lbl{{font-size:11px;color:var(--muted);margin-top:2px}}
  .tbl-wrap{{padding:0 16px 24px;overflow-x:auto}}
  table{{width:100%;border-collapse:collapse;background:var(--card);
    border:1px solid var(--border);border-radius:8px;overflow:hidden}}
  th{{background:var(--green-lt);color:var(--green-dk);font-size:11px;font-weight:700;
    text-transform:uppercase;letter-spacing:.05em;padding:8px 10px;text-align:right;
    border-bottom:2px solid var(--border);position:sticky;top:0;z-index:1;white-space:nowrap}}
  th:first-child,th:nth-child(2),th:nth-child(3){{text-align:left}}
  td{{padding:6px 10px;border-bottom:1px solid var(--border);text-align:right;
    font-variant-numeric:tabular-nums;vertical-align:middle}}
  td:first-child,td:nth-child(2),td:nth-child(3){{text-align:left}}
  tr:last-child td{{border-bottom:none}}
  tr:hover td{{background:var(--row-hover)}}
  .badge{{display:inline-block;font-size:10px;font-weight:700;padding:2px 7px;
    border-radius:10px;letter-spacing:.04em}}
  .ok{{background:#dcfce7;color:#166534}}
  .warn{{background:#fef3c7;color:#92400e}}
  .bad{{background:#fee2e2;color:#991b1b}}
  .miss{{background:#f3f4f6;color:#6b7280}}
  .miss-val{{color:#9ca3af;font-style:italic;font-size:11px}}
  .info{{padding:4px 16px;font-size:11px;color:var(--muted)}}
  .chart-card{{background:var(--card);border:1px solid var(--border);border-radius:8px;
    margin:12px 16px 0;padding:14px 18px}}
  .chart-card h3{{font-size:12px;font-weight:700;color:var(--text);margin:0 0 6px;
    text-transform:uppercase;letter-spacing:.05em}}
  .chart-card .hint{{font-size:11px;color:var(--muted);margin:0 0 8px}}
  .chart-card svg{{width:100%;height:auto;max-height:340px}}
  .chart-controls{{display:flex;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap}}
  .chart-controls select{{padding:4px 8px;font-size:12px}}
  .chart-controls label{{font-size:10px}}
  /* Column-group tints — MSCI=blue, Backstop=amber, PCAP=violet */
  th.g-msci, td.g-msci{{background:#eff6ff}}
  th.g-bs,   td.g-bs  {{background:#fffbeb}}
  th.g-pcap, td.g-pcap{{background:#f5f3ff}}
  tr:hover td.g-msci{{background:#dbeafe}}
  tr:hover td.g-bs  {{background:#fef3c7}}
  tr:hover td.g-pcap{{background:#ede9fe}}
  .group-row th{{font-size:10px;letter-spacing:.1em;padding:6px 10px;text-align:center !important;
    background:#eff6ff;border-bottom:2px solid #93c5fd;color:#1e40af}}
  .group-row th.g-bs  {{background:#fffbeb;border-bottom-color:#fcd34d;color:#92400e}}
  .group-row th.g-pcap{{background:#f5f3ff;border-bottom-color:#c4b5fd;color:#5b21b6}}
  .group-row th.spacer{{background:transparent;border-bottom-color:transparent}}
</style>
</head>
<body>
<div class="hero">
  <span class="hero-logo">__MAPLE__</span>
  <div class="hero-text">
    <div class="brand">Blue Maple Foundation</div>
    <h1>{title}</h1>
  </div>
  <span class="sub">Anonymized demo &mdash; {subtitle}</span>
</div>
<div class="toolbar">
  <label for="per">Period</label>
  <select id="per"></select>
  <label for="srch" style="margin-left:16px">Filter</label>
  <input id="srch" type="text" placeholder="fund name or asset class..." style="width:220px">
  <label for="cls" style="margin-left:16px">Asset class</label>
  <select id="cls"><option value="">All</option></select>
  <span class="col-picker-host" style="margin-left:auto"></span>
</div>
<div class="cards" id="cards"></div>
<div class="chart-card">
  <h3 id="scatter-title">Reconciliation scatter</h3>
  <div class="chart-controls">
    <label for="sc-x">X axis</label>
    <select id="sc-x">
      <option value="msci">MSCI</option>
      <option value="bs">Backstop</option>
      <option value="pcap">PCAP</option>
    </select>
    <label for="sc-y" style="margin-left:8px">Y axis</label>
    <select id="sc-y">
      <option value="msci">MSCI</option>
      <option value="bs" selected>Backstop</option>
      <option value="pcap">PCAP</option>
    </select>
    <label for="sc-metric" style="margin-left:8px">Metric</label>
    <select id="sc-metric">
      <option value="nav">NAV ($M)</option>
      <option value="commitment">Commitment ($M)</option>
      <option value="unfunded">Unfunded ($M)</option>
      <option value="paid_in">Paid-in ($M)</option>
      <option value="distributions">Distributions ($M)</option>
      <option value="tvpi">TVPI (x)</option>
      <option value="dpi">DPI (x)</option>
    </select>
  </div>
  <p class="hint">Each dot is a fund. Points on the dashed diagonal agree perfectly; points off it are the reconciliation gaps. Hover for the fund name and exact figures.</p>
  <svg id="scatter" viewBox="0 0 800 320" preserveAspectRatio="xMidYMid meet"></svg>
</div>
<p class="info" id="info"></p>
<div class="tbl-wrap">
<table>
  <thead>
    <tr class="group-row">
      <th class="spacer" colspan="3"></th>
      <th class="g-msci" data-group="msci" colspan="7">MSCI</th>
      <th class="g-bs"   data-group="bs"   colspan="7">Backstop</th>
      <th class="g-pcap" data-group="pcap" colspan="7">PCAP (capital account)</th>
      <th class="spacer"></th>
    </tr>
    <tr>
      <th data-col="fund_name">Fund Name</th>
      <th data-col="asset_class">Class</th>
      <th data-col="vintage_year">Vintage</th>
      <th class="g-msci" data-col="msci_commitment"    data-sys="msci">Comm</th>
      <th class="g-msci" data-col="msci_unfunded"      data-sys="msci">Unf</th>
      <th class="g-msci" data-col="msci_paid_in"       data-sys="msci">Paid-in</th>
      <th class="g-msci" data-col="msci_distributions" data-sys="msci">Distrib</th>
      <th class="g-msci" data-col="msci_nav"           data-sys="msci">NAV</th>
      <th class="g-msci" data-col="msci_tvpi"          data-sys="msci">TVPI</th>
      <th class="g-msci" data-col="msci_dpi"           data-sys="msci">DPI</th>
      <th class="g-bs"   data-col="bs_commitment"      data-sys="bs">Comm</th>
      <th class="g-bs"   data-col="bs_unfunded"        data-sys="bs">Unf</th>
      <th class="g-bs"   data-col="bs_paid_in"         data-sys="bs">Paid-in</th>
      <th class="g-bs"   data-col="bs_distributions"   data-sys="bs">Distrib</th>
      <th class="g-bs"   data-col="bs_nav"             data-sys="bs">NAV</th>
      <th class="g-bs"   data-col="bs_tvpi"            data-sys="bs">TVPI</th>
      <th class="g-bs"   data-col="bs_dpi"             data-sys="bs">DPI</th>
      <th class="g-pcap" data-col="pcap_commitment"    data-sys="pcap" data-default-hidden="1">Comm</th>
      <th class="g-pcap" data-col="pcap_unfunded"      data-sys="pcap" data-default-hidden="1">Unf</th>
      <th class="g-pcap" data-col="pcap_paid_in"       data-sys="pcap" data-default-hidden="1">Paid-in</th>
      <th class="g-pcap" data-col="pcap_distributions" data-sys="pcap" data-default-hidden="1">Distrib</th>
      <th class="g-pcap" data-col="pcap_nav"           data-sys="pcap">NAV</th>
      <th class="g-pcap" data-col="pcap_tvpi"          data-sys="pcap">TVPI</th>
      <th class="g-pcap" data-col="pcap_dpi"           data-sys="pcap">DPI</th>
      <th data-col="status">Status</th>
    </tr>
  </thead>
  <tbody id="tbody"></tbody>
</table>
</div>
<script>
const ALL = {rows_js};
const PERIODS = {periods_js};
const per  = document.getElementById("per");
const srch = document.getElementById("srch");
const cls  = document.getElementById("cls");
const tbody = document.getElementById("tbody");
const cards = document.getElementById("cards");
const info  = document.getElementById("info");

PERIODS.forEach(p=>{{const o=document.createElement("option");o.value=p;o.textContent=p;per.appendChild(o)}});
if(PERIODS.length) per.value=PERIODS[PERIODS.length-1];
[...new Set(ALL.map(r=>r.asset_class).filter(Boolean))].sort().forEach(c=>{{
  const o=document.createElement("option");o.value=c;o.textContent=c;cls.appendChild(o);
}});

// System -> field-name prefix
const SYS = {{ msci: "msci_", bs: "bs_", pcap: "pcap_" }};
const SYS_LABEL = {{ msci: "MSCI", bs: "Backstop", pcap: "PCAP" }};
// Metric -> {{ field suffix, formatter, axis-label suffix, is-ratio }}
const METRIC = {{
  nav:           {{ key: "nav",           label: "NAV ($M)",            fmt: "money" }},
  commitment:    {{ key: "commitment",    label: "Commitment ($M)",     fmt: "money" }},
  unfunded:      {{ key: "unfunded",      label: "Unfunded ($M)",       fmt: "money" }},
  paid_in:       {{ key: "paid_in",       label: "Paid-in ($M)",        fmt: "money" }},
  distributions: {{ key: "distributions", label: "Distributions ($M)",  fmt: "money" }},
  tvpi:          {{ key: "tvpi",          label: "TVPI (x)",            fmt: "ratio" }},
  dpi:           {{ key: "dpi",           label: "DPI (x)",             fmt: "ratio" }},
}};
function fieldOf(sys, metric){{ return SYS[sys] + METRIC[metric].key; }}

const fmtM=(v,d=1)=>v==null?'<span class="miss-val">&mdash;</span>':(v/1e6).toFixed(d);
const fmtR=(v,d=2)=>v==null?'<span class="miss-val">&mdash;</span>':v.toFixed(d)+"x";

function status(r){{
  const[m,b]=[r.msci_nav,r.bs_nav];
  if(m==null&&b==null)return["miss","No Data"];
  if(m==null||b==null)return["miss","Unmatched"];
  const d=Math.abs(m-b)/Math.max(Math.abs(m),1);
  if(d<=.05)return["ok","Match"];
  if(d<=.20)return["warn","Variance"];
  return["bad","Mismatch"];
}}

function sysCells(r, sys){{
  const p = SYS[sys];
  function cell(k, html){{
    return `<td class="g-${{sys}}" data-col="${{p+k}}" data-sys="${{sys}}">${{html}}</td>`;
  }}
  return cell("commitment",    fmtM(r[p+"commitment"])) +
         cell("unfunded",      fmtM(r[p+"unfunded"])) +
         cell("paid_in",       fmtM(r[p+"paid_in"])) +
         cell("distributions", fmtM(r[p+"distributions"])) +
         cell("nav",           `<strong>${{fmtM(r[p+"nav"])}}</strong>`) +
         cell("tvpi",          fmtR(r[p+"tvpi"])) +
         cell("dpi",           fmtR(r[p+"dpi"]));
}}

function render(){{
  const period=per.value,q=srch.value.toLowerCase().trim(),ac=cls.value;
  let rows=ALL.filter(r=>r.as_of===period);
  if(ac) rows=rows.filter(r=>r.asset_class===ac);
  if(q)  rows=rows.filter(r=>r.fund_name.toLowerCase().includes(q)||(r.asset_class||"").toLowerCase().includes(q));
  let nOk=0,nW=0,nB=0;
  rows.forEach(r=>{{const[s]=status(r);if(s==="ok")nOk++;else if(s==="warn")nW++;else nB++;}});
  cards.innerHTML=`
    <div class="card"><div class="num">${{rows.length}}</div><div class="lbl">Funds shown</div></div>
    <div class="card"><div class="num" style="color:var(--ok)">${{nOk}}</div><div class="lbl">Match</div></div>
    <div class="card"><div class="num" style="color:var(--warn)">${{nW}}</div><div class="lbl">Variance</div></div>
    <div class="card"><div class="num" style="color:var(--alert)">${{nB}}</div><div class="lbl">Mismatch</div></div>`;
  const total=ALL.filter(r=>r.as_of===period).length;
  info.textContent=rows.length===total?`Showing all ${{rows.length}} funds for ${{period}}`:`Showing ${{rows.length}} of ${{total}} funds`;
  tbody.innerHTML=rows.map(r=>{{
    const[sc,sl]=status(r);
    return`<tr>
      <td data-col="fund_name"><strong>${{r.fund_name}}</strong></td>
      <td data-col="asset_class">${{r.asset_class||""}}</td>
      <td data-col="vintage_year">${{r.vintage_year||""}}</td>
      ${{sysCells(r,"msci")}}
      ${{sysCells(r,"bs")}}
      ${{sysCells(r,"pcap")}}
      <td data-col="status"><span class="badge ${{sc}}">${{sl}}</span></td>
    </tr>`;
  }}).join("");
  renderScatter(rows);
}}
__SCATTER_JS__
per.addEventListener("change",render);
srch.addEventListener("input",render);
cls.addEventListener("change",render);
document.getElementById("sc-x").addEventListener("change",render);
document.getElementById("sc-y").addEventListener("change",render);
document.getElementById("sc-metric").addEventListener("change",render);
render();
</script>
__COL_RESIZER__
__COL_PICKER__
</body>
</html>"""


def _public_recon_html(title: str, subtitle: str, rows: list[dict]) -> str:
    periods    = sorted({r["as_of"] for r in rows})
    rows_js    = json.dumps(rows, ensure_ascii=False, allow_nan=False)
    periods_js = json.dumps(periods, ensure_ascii=False)

    # Metric metadata. fmt: "money" = divide by 1e6 + 1dp, "pct" = ×100 + 2dp + %
    # default_hidden: starts hidden in the column picker
    pub_metrics = [
        ("market_value", "MV",       "money", False),
        ("ret_mtd",      "MTD %",    "pct",   False),
        ("ret_ytd",      "YTD %",    "pct",   False),
        ("ret_fytd",     "FYTD %",   "pct",   False),
        ("ret_trail_1y", "1Y %",     "pct",   True),
        ("ret_trail_3y", "3Y %",     "pct",   True),
        ("pnl_mtd",      "MTD PnL",  "money", True),
        ("pnl_ytd",      "YTD PnL",  "money", True),
        ("pnl_fytd",     "FYTD PnL", "money", True),
        ("pnl_trail_1y", "1Y PnL",   "money", True),
        ("pnl_trail_3y", "3Y PnL",   "money", True),
    ]
    systems = [("msci", "MSCI"), ("bs", "Backstop"), ("pcap", "PCAP")]

    # Static columns. (id, label, default_hidden)
    static_cols = [
        ("fund_name",       "Fund Name", False),
        ("asset_class",     "Class",     False),
        ("sub_asset_class", "Sub-class", True),
        ("manager_name",    "Manager",   False),
    ]

    # Default-hidden flags for PCAP (sparse data in public recon)
    pcap_hidden_metrics = {"ret_trail_1y", "ret_trail_3y",
                           "pnl_mtd", "pnl_ytd", "pnl_fytd", "pnl_trail_1y", "pnl_trail_3y"}

    # Build header rows
    group_row = '<tr class="group-row">'
    group_row += f'<th class="spacer" colspan="{len(static_cols)}"></th>'
    for sys_id, sys_label in systems:
        group_row += f'<th class="g-{sys_id}" data-group="{sys_id}" colspan="{len(pub_metrics)}">{sys_label}</th>'
    group_row += '<th class="spacer"></th></tr>'

    leaf_row = '<tr>'
    for cid, clabel, chidden in static_cols:
        dh = ' data-default-hidden="1"' if chidden else ''
        leaf_row += f'<th data-col="{cid}"{dh}>{clabel}</th>'
    for sys_id, _ in systems:
        for m_key, m_label, _fmt, m_hidden in pub_metrics:
            hidden = m_hidden or (sys_id == "pcap" and m_key in pcap_hidden_metrics)
            dh = ' data-default-hidden="1"' if hidden else ''
            leaf_row += f'<th class="g-{sys_id}" data-col="{sys_id}_{m_key}" data-sys="{sys_id}"{dh}>{m_label}</th>'
    leaf_row += '<th data-col="status">Status</th></tr>'

    metrics_js = json.dumps(
        [{"key": m[0], "label": m[1], "fmt": m[2]} for m in pub_metrics],
        ensure_ascii=False,
    )
    systems_js = json.dumps(
        [{"id": s[0], "prefix": s[0] + "_", "label": s[1]} for s in systems],
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  :root{{--bg:#f7f8fa;--card:#fff;--border:#e3e6ec;--text:#1f2937;
    --muted:#6b7280;--ok:#16a34a;--warn:#d97706;--alert:#dc2626;
    --green:#1d4ed8;--green-dk:#1e3a8a;--green-lt:#dbeafe;--row-hover:#f1f5f9}}
  *,*::before,*::after{{box-sizing:border-box}}
  html,body{{margin:0;padding:0;background:var(--bg);color:var(--text);
    font-family:-apple-system,'Inter',Segoe UI,Roboto,sans-serif;font-size:13px}}
  .hero{{min-height:84px;background:linear-gradient(135deg,#0b1e54,#1d4ed8);
    display:flex;align-items:center;padding:14px 24px;gap:16px}}
  .hero-logo{{display:inline-flex;align-items:center;justify-content:center;
    height:48px;width:48px;flex-shrink:0;
    filter:drop-shadow(0 1px 3px rgba(0,0,0,.3))}}
  .hero-logo svg{{height:100%;width:100%}}
  .hero-text{{display:flex;flex-direction:column;gap:2px}}
  .hero-text .brand{{color:#bfdbfe;font-size:10px;font-weight:700;letter-spacing:.16em;
    text-transform:uppercase}}
  .hero h1{{color:#fff;font-size:18px;font-weight:700;margin:0}}
  .hero .sub{{color:rgba(255,255,255,.75);font-size:12px;margin-left:auto;text-align:right}}
  .toolbar{{display:flex;align-items:center;gap:12px;padding:12px 16px;
    background:var(--card);border-bottom:1px solid var(--border);flex-wrap:wrap}}
  label{{font-size:11px;font-weight:600;color:var(--muted);
    text-transform:uppercase;letter-spacing:.05em}}
  select,input{{border:1px solid var(--border);border-radius:5px;padding:5px 9px;
    font-size:13px;font-family:inherit;color:var(--text);background:#fff}}
  select:focus,input:focus{{outline:2px solid var(--green);outline-offset:1px;border-color:transparent}}
  .cards{{display:flex;gap:12px;padding:12px 16px}}
  .card{{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:12px 18px;min-width:130px}}
  .card .num{{font-size:22px;font-weight:700;color:var(--green)}}
  .card .lbl{{font-size:11px;color:var(--muted);margin-top:2px}}
  .tbl-wrap{{padding:0 16px 24px;overflow-x:auto}}
  table{{width:100%;border-collapse:collapse;background:var(--card);
    border:1px solid var(--border);border-radius:8px;overflow:hidden}}
  th{{background:var(--green-lt);color:var(--green-dk);font-size:11px;font-weight:700;
    text-transform:uppercase;letter-spacing:.05em;padding:8px 10px;text-align:right;
    border-bottom:2px solid var(--border);position:sticky;top:0;z-index:1;white-space:nowrap}}
  th[data-col="fund_name"],th[data-col="asset_class"],th[data-col="sub_asset_class"],
  th[data-col="manager_name"]{{text-align:left}}
  td{{padding:6px 10px;border-bottom:1px solid var(--border);text-align:right;
    font-variant-numeric:tabular-nums;vertical-align:middle}}
  td[data-col="fund_name"],td[data-col="asset_class"],td[data-col="sub_asset_class"],
  td[data-col="manager_name"]{{text-align:left}}
  tr:last-child td{{border-bottom:none}}
  tr:hover td{{background:var(--row-hover)}}
  .badge{{display:inline-block;font-size:10px;font-weight:700;padding:2px 7px;
    border-radius:10px;letter-spacing:.04em}}
  .ok{{background:#dcfce7;color:#166534}}
  .warn{{background:#fef3c7;color:#92400e}}
  .bad{{background:#fee2e2;color:#991b1b}}
  .miss{{background:#f3f4f6;color:#6b7280}}
  .miss-val{{color:#9ca3af;font-style:italic;font-size:11px}}
  .pct{{color:var(--muted)}}
  .info{{padding:4px 16px;font-size:11px;color:var(--muted)}}
  .chart-card{{background:var(--card);border:1px solid var(--border);border-radius:8px;
    margin:12px 16px 0;padding:14px 18px}}
  .chart-card h3{{font-size:12px;font-weight:700;color:var(--text);margin:0 0 6px;
    text-transform:uppercase;letter-spacing:.05em}}
  .chart-card .hint{{font-size:11px;color:var(--muted);margin:0 0 8px}}
  .chart-card svg{{width:100%;height:auto;max-height:340px}}
  .chart-controls{{display:flex;align-items:center;gap:10px;margin-bottom:10px;flex-wrap:wrap}}
  .chart-controls select{{padding:4px 8px;font-size:12px}}
  .chart-controls label{{font-size:10px}}
  th.g-msci, td.g-msci{{background:#eff6ff}}
  th.g-bs,   td.g-bs  {{background:#fffbeb}}
  th.g-pcap, td.g-pcap{{background:#f5f3ff}}
  tr:hover td.g-msci{{background:#dbeafe}}
  tr:hover td.g-bs  {{background:#fef3c7}}
  tr:hover td.g-pcap{{background:#ede9fe}}
  .group-row th{{font-size:10px;letter-spacing:.1em;padding:6px 10px;text-align:center !important;
    background:#eff6ff;border-bottom:2px solid #93c5fd;color:#1e40af}}
  .group-row th.g-bs  {{background:#fffbeb;border-bottom-color:#fcd34d;color:#92400e}}
  .group-row th.g-pcap{{background:#f5f3ff;border-bottom-color:#c4b5fd;color:#5b21b6}}
  .group-row th.spacer{{background:transparent;border-bottom-color:transparent}}
</style>
</head>
<body>
<div class="hero">
  <span class="hero-logo">__MAPLE__</span>
  <div class="hero-text">
    <div class="brand">Blue Maple Foundation</div>
    <h1>{title}</h1>
  </div>
  <span class="sub">Anonymized demo &mdash; {subtitle}</span>
</div>
<div class="toolbar">
  <label for="per">Period</label>
  <select id="per"></select>
  <label for="srch" style="margin-left:16px">Filter</label>
  <input id="srch" type="text" placeholder="fund or manager name..." style="width:220px">
  <label for="cls" style="margin-left:16px">Asset class</label>
  <select id="cls"><option value="">All</option></select>
  <span class="col-picker-host" style="margin-left:auto"></span>
</div>
<div class="cards" id="cards"></div>
<div class="chart-card">
  <h3 id="scatter-title">Reconciliation scatter</h3>
  <div class="chart-controls">
    <label for="sc-x">X axis</label>
    <select id="sc-x">
      <option value="msci">MSCI</option>
      <option value="bs">Backstop</option>
      <option value="pcap">PCAP</option>
    </select>
    <label for="sc-y" style="margin-left:8px">Y axis</label>
    <select id="sc-y">
      <option value="msci">MSCI</option>
      <option value="bs" selected>Backstop</option>
      <option value="pcap">PCAP</option>
    </select>
    <label for="sc-metric" style="margin-left:8px">Metric</label>
    <select id="sc-metric"></select>
  </div>
  <p class="hint">Each dot is a fund. Points on the dashed diagonal agree perfectly; off-diagonal dots are reconciliation gaps. Hover for fund name and figures.</p>
  <svg id="scatter" viewBox="0 0 800 320" preserveAspectRatio="xMidYMid meet"></svg>
</div>
<p class="info" id="info"></p>
<div class="tbl-wrap">
<table>
  <thead>
    {group_row}
    {leaf_row}
  </thead>
  <tbody id="tbody"></tbody>
</table>
</div>
<script>
const ALL = {rows_js};
const PERIODS = {periods_js};
const METRICS_ARR = {metrics_js};
const SYSTEMS_ARR = {systems_js};
const METRIC = {{}}; METRICS_ARR.forEach(function(m){{ METRIC[m.key] = m; }});
const SYS    = {{}}; SYSTEMS_ARR.forEach(function(s){{ SYS[s.id]   = s; }});
const SYS_LABEL = {{}}; SYSTEMS_ARR.forEach(function(s){{ SYS_LABEL[s.id] = s.label; }});
function fieldOf(sys, metric){{ return SYS[sys].prefix + METRIC[metric].key; }}

const per  = document.getElementById("per");
const srch = document.getElementById("srch");
const cls  = document.getElementById("cls");
const tbody = document.getElementById("tbody");
const cards = document.getElementById("cards");
const info  = document.getElementById("info");
const metricSel = document.getElementById("sc-metric");

// Populate metric dropdown
METRICS_ARR.forEach(function(m){{
  var o = document.createElement("option");
  o.value = m.key; o.textContent = m.label;
  metricSel.appendChild(o);
}});

PERIODS.forEach(p=>{{const o=document.createElement("option");o.value=p;o.textContent=p;per.appendChild(o)}});
if(PERIODS.length) per.value=PERIODS[PERIODS.length-1];
[...new Set(ALL.map(r=>r.asset_class).filter(Boolean))].sort().forEach(c=>{{
  const o=document.createElement("option");o.value=c;o.textContent=c;cls.appendChild(o);
}});

function fmtVal(v, kind){{
  if (v == null) return '<span class="miss-val">&mdash;</span>';
  if (kind === "money") return (v/1e6).toFixed(1);
  if (kind === "pct")   return '<span class="pct">' + (v*100).toFixed(2) + '%</span>';
  return String(v);
}}
function fmtScalar(v, kind){{
  if (kind === "money") return (v/1e6).toFixed(1);
  if (kind === "pct")   return (v*100).toFixed(2) + '%';
  return v.toFixed(2);
}}

function status(r){{
  const[m,b]=[r.msci_market_value,r.bs_market_value];
  if(m==null&&b==null)return["miss","No Data"];
  if(m==null||b==null)return["miss","Unmatched"];
  const d=Math.abs(m-b)/Math.max(Math.abs(m),1);
  if(d<=.05)return["ok","Match"];
  if(d<=.20)return["warn","Variance"];
  return["bad","Mismatch"];
}}

function sysCells(r, sys){{
  return METRICS_ARR.map(function(m){{
    var v = r[sys.prefix + m.key];
    return '<td class="g-' + sys.id + '" data-col="' + (sys.prefix + m.key) +
           '" data-sys="' + sys.id + '">' + fmtVal(v, m.fmt) + '</td>';
  }}).join('');
}}

function render(){{
  const period=per.value,q=srch.value.toLowerCase().trim(),ac=cls.value;
  let rows=ALL.filter(r=>r.as_of===period);
  if(ac) rows=rows.filter(r=>r.asset_class===ac);
  if(q)  rows=rows.filter(r=>
    r.fund_name.toLowerCase().includes(q)||
    (r.manager_name||"").toLowerCase().includes(q)||
    (r.asset_class||"").toLowerCase().includes(q));
  let nOk=0,nW=0,nB=0;
  rows.forEach(r=>{{const[s]=status(r);if(s==="ok")nOk++;else if(s==="warn")nW++;else nB++;}});
  cards.innerHTML=`
    <div class="card"><div class="num">${{rows.length}}</div><div class="lbl">Funds shown</div></div>
    <div class="card"><div class="num" style="color:var(--ok)">${{nOk}}</div><div class="lbl">Match</div></div>
    <div class="card"><div class="num" style="color:var(--warn)">${{nW}}</div><div class="lbl">Variance</div></div>
    <div class="card"><div class="num" style="color:var(--alert)">${{nB}}</div><div class="lbl">Mismatch</div></div>`;
  const total=ALL.filter(r=>r.as_of===period).length;
  info.textContent=rows.length===total?`Showing all ${{rows.length}} funds for ${{period}}`:`Showing ${{rows.length}} of ${{total}} funds`;
  tbody.innerHTML=rows.map(function(r){{
    var st = status(r);
    return '<tr>' +
      '<td data-col="fund_name"><strong>' + (r.fund_name||"") + '</strong></td>' +
      '<td data-col="asset_class">' + (r.asset_class||"") + '</td>' +
      '<td data-col="sub_asset_class">' + (r.sub_asset_class||"") + '</td>' +
      '<td data-col="manager_name">' + (r.manager_name||"") + '</td>' +
      SYSTEMS_ARR.map(function(s){{ return sysCells(r, s); }}).join('') +
      '<td data-col="status"><span class="badge ' + st[0] + '">' + st[1] + '</span></td>' +
    '</tr>';
  }}).join("");
  renderScatter(rows);
}}

__SCATTER_JS__

per.addEventListener("change",render);
srch.addEventListener("input",render);
cls.addEventListener("change",render);
document.getElementById("sc-x").addEventListener("change",render);
document.getElementById("sc-y").addEventListener("change",render);
metricSel.addEventListener("change",render);
render();
</script>
__COL_RESIZER__
__COL_PICKER__
</body>
</html>"""


def build_private_recon() -> None:
    print("\n[3/4] Private Recon demo")
    if not PRIVATE_DB.exists():
        print(f"  SKIP -- {PRIVATE_DB} not found")
        return
    try:
        rows = _query(PRIVATE_DB, _PRIVATE_SQL)
        num_fields = [
            "msci_commitment","msci_unfunded","msci_paid_in","msci_distributions",
            "msci_nav","msci_tvpi","msci_dpi",
            "bs_commitment","bs_unfunded","bs_paid_in","bs_distributions",
            "bs_nav","bs_tvpi","bs_dpi",
            "pcap_commitment","pcap_unfunded","pcap_paid_in","pcap_distributions",
            "pcap_nav","pcap_tvpi","pcap_dpi",
        ]
        rows = _anon_rows(rows, num_fields)
        html = (
            _private_recon_html(
                "Private Fund Recon Demo",
                "capital account vs MSCI vs Backstop reconciliation",
                rows,
            )
            .replace("__MAPLE__", MAPLE_SVG)
            .replace("__SCATTER_JS__", SCATTER_JS)
            .replace("__COL_RESIZER__", COL_RESIZER_JS)
            .replace("__COL_PICKER__", COL_PICKER_JS)
        )
        out = HERE / "private-recon.html"
        out.write_text(html, encoding="utf-8")
        print(f"  -> private-recon.html  ({len(rows)} fund-period rows, {out.stat().st_size // 1024} KB)")
    except Exception as ex:
        import traceback; traceback.print_exc()
        print(f"  ERROR: {ex}")


def build_public_recon() -> None:
    print("\n[4/4] Public Recon demo")
    if not PUBLIC_DB.exists():
        print(f"  SKIP -- {PUBLIC_DB} not found")
        return
    try:
        rows = _query(PUBLIC_DB, _PUBLIC_SQL)
        num_fields = []
        for sys in ("msci_", "bs_", "pcap_"):
            for m in ("market_value","ret_mtd","ret_ytd","ret_fytd","ret_trail_1y","ret_trail_3y",
                      "pnl_mtd","pnl_ytd","pnl_fytd","pnl_trail_1y","pnl_trail_3y"):
                num_fields.append(sys + m)
        rows = _anon_rows(rows, num_fields)
        html = (
            _public_recon_html(
                "Public Fund Recon Demo",
                "MSCI vs Backstop reconciliation -- monthly",
                rows,
            )
            .replace("__MAPLE__", MAPLE_SVG)
            .replace("__SCATTER_JS__", SCATTER_JS)
            .replace("__COL_RESIZER__", COL_RESIZER_JS)
            .replace("__COL_PICKER__", COL_PICKER_JS)
        )
        out = HERE / "public-recon.html"
        out.write_text(html, encoding="utf-8")
        print(f"  -> public-recon.html  ({len(rows)} fund-period rows, {out.stat().st_size // 1024} KB)")
    except Exception as ex:
        import traceback; traceback.print_exc()
        print(f"  ERROR: {ex}")


# ─────────────────────────────────────────────────────────────────────────────
# Index page
# ─────────────────────────────────────────────────────────────────────────────

def build_index() -> None:
    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>__BRAND__ &middot; Analytics Demos</title>
<style>
  *,*::before,*::after{box-sizing:border-box}
  html,body{margin:0;padding:0;background:#f7f8fa;
    font-family:-apple-system,'Inter',Segoe UI,Roboto,sans-serif;color:#1f2937}
  .hero{background:linear-gradient(135deg,#0b1e54,#1d4ed8);padding:48px 32px;text-align:center}
  .hero-logo{display:inline-flex;align-items:center;justify-content:center;
    height:72px;width:72px;margin-bottom:16px;filter:drop-shadow(0 2px 6px rgba(0,0,0,.25))}
  .hero-logo svg{height:100%;width:100%}
  .hero h1{color:#fff;font-size:32px;font-weight:800;margin:0 0 10px;letter-spacing:.01em}
  .hero .brand{color:#bfdbfe;font-size:13px;font-weight:600;letter-spacing:.18em;
    text-transform:uppercase;margin-bottom:6px}
  .hero p{color:rgba(255,255,255,.78);font-size:15px;margin:8px auto 0;max-width:640px}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));
    gap:20px;padding:32px;max-width:1100px;margin:0 auto}
  .card{background:#fff;border:1px solid #e3e6ec;border-radius:12px;padding:24px;
    text-decoration:none;color:inherit;display:block;
    transition:box-shadow .15s,transform .15s}
  .card:hover{box-shadow:0 8px 24px rgba(0,0,0,.1);transform:translateY(-2px)}
  .icon{font-size:32px;margin-bottom:12px}
  .card h2{font-size:17px;font-weight:700;margin:0 0 8px;color:#1d4ed8}
  .card p{font-size:13px;color:#6b7280;margin:0;line-height:1.5}
  .tag{display:inline-block;margin-top:14px;font-size:11px;font-weight:600;
    padding:3px 9px;border-radius:10px;background:#dbeafe;color:#1e3a8a;
    text-transform:uppercase;letter-spacing:.05em}
  footer{text-align:center;padding:24px;font-size:12px;color:#9ca3af}
</style>
</head>
<body>
<div class="hero">
  <div class="hero-logo">__MAPLE__</div>
  <div class="brand">__BRAND__</div>
  <h1>Investment Analytics Demos</h1>
  <p>Anonymized demos of internal fund analytics tools &mdash; all names and figures shown are fictional.</p>
</div>
<div class="grid">
  <a class="card" href="performance.html">
    <div class="icon">&#x1F4C8;</div>
    <h2>Performance Report</h2>
    <p>Interactive multi-snapshot dashboard showing fund-level returns, valuation bridges,
       dollar PnL, and peer rankings across asset classes.</p>
    <span class="tag">Monthly snapshots &middot; 245+ managers</span>
  </a>
  <a class="card" href="signoffs.html">
    <div class="icon">&#x2705;</div>
    <h2>Recon Sign-offs</h2>
    <p>Performance reconciliation dashboard comparing two data systems (MSCI vs Backstop)
       with manager-level variance analysis and sign-off workflow.</p>
    <span class="tag">Multi-source recon &middot; Sign-off tracking</span>
  </a>
  <a class="card" href="private-recon.html">
    <div class="icon">&#x1F512;</div>
    <h2>Private Fund Recon</h2>
    <p>Capital account statement reconciliation across MSCI, Backstop, and PDF extractions
       for a private funds portfolio spanning multiple quarterly periods.</p>
    <span class="tag">Quarterly &middot; PCAP extraction</span>
  </a>
  <a class="card" href="public-recon.html">
    <div class="icon">&#x1F4CA;</div>
    <h2>Public Fund Recon</h2>
    <p>Monthly reconciliation of publicly-traded fund positions across MSCI and Backstop
       data sources, with match status and variance flagging.</p>
    <span class="tag">Monthly &middot; MSCI &middot; Backstop</span>
  </a>
</div>
<footer>All names, fund identifiers, and financial figures shown are fictional and have no relation to any real entity.</footer>
</body>
</html>"""
    html = html.replace("__BRAND__", BRAND_NAME).replace("__MAPLE__", MAPLE_SVG)
    out = HERE / "index.html"
    out.write_text(html, encoding="utf-8")
    print("\n  -> index.html")


# ─────────────────────────────────────────────────────────────────────────────
# netlify.toml
# ─────────────────────────────────────────────────────────────────────────────

def write_netlify_toml() -> None:
    toml = HERE / "netlify.toml"
    if not toml.exists():
        toml.write_text(
            '[build]\n  publish = "."\n  command = ""\n\n'
            '[[headers]]\n  for = "/*"\n  [headers.values]\n'
            '    X-Frame-Options = "SAMEORIGIN"\n'
            '    X-Content-Type-Options = "nosniff"\n',
            encoding="utf-8",
        )
        print("  -> netlify.toml")


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("Building anonymized demo dashboards")
    print("=" * 60)

    build_perf()
    build_signoffs()
    build_private_recon()
    build_public_recon()
    build_index()
    write_netlify_toml()

    print("\nDone. Files in:", HERE)
    print("To deploy: drag the 'Demo Dashboards' folder into Netlify.")
