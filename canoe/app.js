// Canoe Document Downloader — Blue Maple Foundation redesign.

const $ = (sel) => document.querySelector(sel);

async function api(path, opts = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}: ${(await r.text()).slice(0, 200)}`);
  return r.json();
}

// ───────────────────────────────────────────────────────────────────────────
// Smart title case + legal-suffix strip (used in dropdown labels + result rows
// + download paths via backend port). Keep the JS copy in sync with backend/text.py.
// ───────────────────────────────────────────────────────────────────────────
const ROMAN = /^[IVXLCDM]+$/;
const DOTTED_ABBR = /^[A-Z](\.[A-Z])+\.?$/;
const ALWAYS_UPPER = new Set([
  "II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX","XX",
  "LP","LLC","LLP","GMBH","AG","NV","BV","SA","SE","SARL","SPA","KG","PLC","NA","SAS","SCSP","SICAV","FCP","AB",
  "US","USA","UK","EU","UAE","NYC","DC",
  "ETF","REIT","SMA","ESG","IRA","SPV","CIT","CLO","KGAA","ADR","API","AI","IT","TMT",
]);
function smartTitleCase(s) {
  if (!s) return s;
  const letters = s.replace(/[^A-Za-z]/g, "");
  if (!letters.length) return s;
  if (letters.length <= 5 && /^[A-Z]+$/.test(letters) && !/\s/.test(s.trim())) return s;
  const upperRatio = (s.match(/[A-Z]/g) || []).length / letters.length;
  if (upperRatio >= 0.7) {
    s = s.split(/(\s+|[-/])/).map((tok) => {
      if (/^\s+$/.test(tok) || tok === "-" || tok === "/") return tok;
      if (/[a-z]/.test(tok)) return tok;
      const core = tok.replace(/^[("'[]+|[.,;:'")\]]+$/g, "");
      if (DOTTED_ABBR.test(core)) return tok.toUpperCase();
      if (ROMAN.test(core) && core.length <= 6) return tok.toUpperCase();
      if (ALWAYS_UPPER.has(core.toUpperCase())) return tok.toUpperCase();
      if (/\d/.test(tok)) return tok;
      const idx = tok.search(/[A-Za-z]/);
      if (idx === -1) return tok;
      return tok.slice(0, idx) + tok.charAt(idx).toUpperCase() + tok.slice(idx + 1).toLowerCase();
    }).join("");
  }
  return stripLegalSuffix(s);
}
const LEGAL_SUFFIX_RE = new RegExp(
  "[\\s,]+(?:" + [
    "GmbH & Co\\. KG", "GmbH & Co KG", "GmbH und Co\\. KG", "& Co\\. KG", "& Co KG",
    "L\\.P\\.", "L\\.P", "LP", "L\\.L\\.C\\.", "L\\.L\\.C", "LLC", "L\\.L\\.P\\.", "L\\.L\\.P", "LLP",
    "Ltd\\.", "Ltd", "Inc\\.", "Inc", "Incorporated", "Corp\\.", "Corp", "Corporation", "Co\\.",
    "GmbH", "P\\.L\\.C\\.", "PLC", "S\\.A\\.R\\.L\\.", "S\\.A\\.R\\.L", "SARL",
    "S\\.A\\.S\\.", "S\\.A\\.S", "SAS", "S\\.A\\.", "S\\.A", "S\\.E\\.", "S\\.E",
    "A\\.G\\.", "A\\.G", "N\\.V\\.", "N\\.V", "B\\.V\\.", "B\\.V", "K\\.G\\.", "K\\.G", "KGaA", "KGAA",
    "S\\.C\\.Sp\\.", "S\\.C\\.Sp", "SCSp", "S\\.p\\.A\\.", "S\\.p\\.A", "SpA",
    "Limited Partnership", "Limited Partner", "Limited",
    "SICAV", "FCP", "SCA", "ULC", "A/S", "Pte\\.", "Pte", "Pty\\.", "Pty",
    "SA", "SE", "AG", "NV", "BV", "KG", "AB",
  ].join("|") + ")\\.?(?=\\s*\\(|\\s*\\.?\\s*$|\\s*,)", "g"
);
function stripLegalSuffix(s) {
  if (!s) return s;
  let prev;
  do { prev = s; s = s.replace(LEGAL_SUFFIX_RE, ""); } while (s !== prev);
  s = s.replace(/\s+/g, " ").trim();
  s = s.replace(/\s*,\s*(?=\()/g, " ");
  s = s.replace(/\s*,\s*$/g, "");
  s = s.replace(/\s+&(\s+\w+\.?)?\s*$/g, "").trim();
  return s;
}

// ───────────────────────────────────────────────────────────────────────────
// State
// ───────────────────────────────────────────────────────────────────────────
let TAXONOMY = null;
let STATS = null;
let FACTS = null;
let FACT_INDEX = 0;
let ASSET_CHART = null;
let SEARCH_TIMER = null;
let MANAGERS = null;             // { managers: [...], unassigned_count, total_with_manager }
let GROUP_BY = "class";          // "class" | "manager" — controls fund dropdown grouping
let MANAGER_FILTER = new Set();  // manager names the user picked in the sidebar
let ACTIVITIES = [];             // [{group, folder, tags: [...]}] from /api/activities
let ALL_DOC_TYPES = [];          // raw /api/types response, used by "Show all" toggle
let SHOW_ALL_DOCTYPES = false;
const FUND_STATS_CACHE = new Map();
const ASSET_COLORS = {
  "Public Equity":         "#006d3b",
  "Hedged Strategies":     "#3d9261",
  "Credit & Fixed Income": "#3a8a96",
  "Private Investments":   "#bfa066",
  "Liquidating Managers":  "#8bc7a1",
  "Other / Unclassified":  "#cbd5e1",
};

// ───────────────────────────────────────────────────────────────────────────
// Health pill
// ───────────────────────────────────────────────────────────────────────────
function setHealth(ok) {
  $("#health-dot").className = `w-2 h-2 rounded-full ${ok ? "ok" : "err"}`;
  $("#health-text").textContent = ok ? "backend ok" : "backend offline";
}

// ───────────────────────────────────────────────────────────────────────────
// Animated counter — counts from 0 to target with ease-out cubic
// ───────────────────────────────────────────────────────────────────────────
function animateCounter(sel, target, duration = 900) {
  const el = $(sel);
  if (!el || target == null) return;
  // Set the final value immediately as a fallback (in case the page isn't visible
  // and RAFs are throttled), then schedule the animation on top.
  el.textContent = Number(target).toLocaleString();
  const start = performance.now();
  function frame() {
    const t = Math.min(1, (performance.now() - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = Math.round(target * eased).toLocaleString();
    if (t < 1) setTimeout(frame, 16);
  }
  // Start from 0 for the actual animation effect.
  el.textContent = "0";
  setTimeout(frame, 16);
}

// ───────────────────────────────────────────────────────────────────────────
// Stats + chart
// ───────────────────────────────────────────────────────────────────────────
async function loadStatsAndChart() {
  try {
    STATS = await api("/api/stats");
  } catch (e) {
    console.warn("stats:", e);
    return;
  }
  const classes = Object.values(STATS.asset_class_counts || {}).filter((v) => v > 0).length;
  animateCounter("#hstat-funds", STATS.total_funds);
  animateCounter("#hstat-docs", STATS.total_docs);
  animateCounter("#hstat-classes", classes);
  animateCounter("#hero-funds", STATS.total_funds);
  animateCounter("#hero-docs", STATS.total_docs);
  animateCounter("#hero-classes", classes);
  $("#hero-badge").textContent =
    `${(STATS.total_funds || 0).toLocaleString()} funds · ${(STATS.total_docs || 0).toLocaleString()} documents · ${classes} asset classes`;
  drawAssetChart();
}

function drawAssetChart() {
  if (!STATS || !window.Chart) return;
  const counts = STATS.asset_class_counts || {};
  const order = ["Public Equity", "Hedged Strategies", "Credit & Fixed Income", "Private Investments", "Liquidating Managers", "Other / Unclassified"];
  const labels = order.filter((k) => counts[k]);
  const data = labels.map((k) => counts[k]);
  const colors = labels.map((k) => ASSET_COLORS[k] || "#a68548");
  const ctx = $("#asset-chart").getContext("2d");
  if (ASSET_CHART) ASSET_CHART.destroy();
  ASSET_CHART = new Chart(ctx, {
    type: "doughnut",
    data: { labels, datasets: [{ data, backgroundColor: colors, borderColor: "#fff", borderWidth: 2, hoverOffset: 8 }] },
    options: {
      responsive: true, maintainAspectRatio: false, cutout: "62%",
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (c) => `${c.label}: ${c.parsed} funds` } },
      },
      onClick: (_e, els) => { if (els.length) filterByAssetClass(labels[els[0].index]); },
    },
  });
  $("#asset-legend").innerHTML = labels.map((k, i) => `
    <li class="flex items-center justify-between cursor-pointer hover:bg-primary-50 px-1.5 py-1 rounded transition" onclick="filterByAssetClass(${JSON.stringify(k).replace(/"/g, '&quot;')})">
      <span class="flex items-center gap-2"><span class="w-3 h-3 rounded" style="background:${colors[i]}"></span>${k}</span>
      <span class="stat-num font-semibold text-primary-800">${data[i]}</span>
    </li>`).join("");
}

function filterByAssetClass(label) {
  const sel = $("#f-asset-class");
  for (const o of sel.options) o.selected = (o.value === label);
  renderFundDropdown();
  document.querySelector("details").open = true;
  scheduleInstantSearch(0);
}
window.filterByAssetClass = filterByAssetClass;

// ───────────────────────────────────────────────────────────────────────────
// Facts carousel
// ───────────────────────────────────────────────────────────────────────────
async function loadFacts() {
  try { FACTS = await api("/api/facts"); } catch { FACTS = []; }
  FACT_INDEX = 0;
  renderFact();
}
function renderFact() {
  const card = $("#fact-card");
  if (!FACTS || !FACTS.length) { card.innerHTML = "<span class='text-primary-400 italic'>No facts yet.</span>"; return; }
  card.classList.remove("fade-in");
  void card.offsetWidth; // restart animation
  card.classList.add("fade-in");
  card.innerHTML = FACTS[FACT_INDEX % FACTS.length];
}
function rotateFact(d) {
  if (!FACTS || !FACTS.length) return;
  FACT_INDEX = (FACT_INDEX + d + FACTS.length) % FACTS.length;
  renderFact();
}
window.rotateFact = rotateFact;
setInterval(() => rotateFact(+1), 12000);

// ───────────────────────────────────────────────────────────────────────────
// Reflection quote
// ───────────────────────────────────────────────────────────────────────────
const REFLECTIONS = [
  ['"The whole is greater than the sum of its parts — but only if you can find the parts."', "On document management"],
  ['"Speed of access compounds. A document found in three seconds beats one found in three minutes, every day."', "On daily tools"],
  ['"What gets measured gets organized. What gets organized gets understood."', "Office of Investments"],
  ['"The right report at the right time is worth more than the most beautiful spreadsheet, three days too late."', "On reporting"],
  ['"Good filing is just good thinking, externalized."', "On organization"],
];
function setReflection() {
  const [q, a] = REFLECTIONS[Math.floor(Math.random() * REFLECTIONS.length)];
  $("#reflection-text").textContent = q;
  $("#reflection-attribution").textContent = `— ${a}`;
}

// ───────────────────────────────────────────────────────────────────────────
// Recent activity feed
// ───────────────────────────────────────────────────────────────────────────
async function loadRecentActivity() {
  let items = [];
  try { items = await api("/api/recent?limit=5"); } catch { return; }
  const feed = $("#recent-feed");
  if (!items.length) { feed.innerHTML = '<li class="text-primary-400 italic">No recent uploads.</li>'; return; }
  feed.innerHTML = items.map((r) => `
    <li class="flex items-start gap-2">
      <span class="w-1.5 h-1.5 mt-1.5 rounded-full bg-primary-500 flex-shrink-0"></span>
      <div class="min-w-0 flex-1">
        <div class="font-medium text-primary-800 leading-snug truncate" title="${(r.name || '').replace(/"/g, '&quot;')}">${(r.name || '').slice(0, 56)}${(r.name || '').length > 56 ? '…' : ''}</div>
        <div class="text-primary-500 text-[10px] mt-0.5">${r.document_type || '—'} · ${smartTitleCase(r.fund || '')} · ${(r.uploaded || '').slice(0, 10)}</div>
      </div>
    </li>`).join("");
}

// ───────────────────────────────────────────────────────────────────────────
// Doc-type chips
// ───────────────────────────────────────────────────────────────────────────
function renderDocTypeChips() {
  if (!STATS?.top_doc_types || !ACTIVITIES.length) {
    $("#doctype-chips").innerHTML = "";
    return;
  }
  // Roll raw Canoe doc-type counts up into the 5 consolidated activities.
  const counts = new Map(STATS.top_doc_types);  // {name: count} from server
  const chips = ACTIVITIES.map((g) => {
    const total = (g.tags || []).reduce((n, t) => n + (counts.get(t) || 0), 0);
    return { name: g.group, tags: g.tags || [], total };
  }).sort((a, b) => b.total - a.total);
  $("#doctype-chips").innerHTML = chips.map((c) => {
    const safeName = c.name.replace(/"/g, '&quot;');
    const tagsAttr = c.tags.join("|").replace(/"/g, '&quot;');
    const label = c.total > 0 ? `${c.name} <span class="chip-count">${c.total.toLocaleString()}</span>` : c.name;
    return `<button class="chip" data-activity="${safeName}" data-tags="${tagsAttr}" onclick="toggleActivityChip(this.dataset.activity, this.dataset.tags)">${label}</button>`;
  }).join("");
}

function toggleActivityChip(activity, tagsStr) {
  // Select / deselect every raw doc-type belonging to this consolidated activity in one click.
  const tags = (tagsStr || "").split("|").filter(Boolean);
  const sel = $("#f-doctype");
  const tagSet = new Set(tags);
  const currentlySelected = Array.from(sel.selectedOptions).some((o) => tagSet.has(o.value));
  for (const o of sel.options) {
    if (tagSet.has(o.value)) o.selected = !currentlySelected;
  }
  document.querySelectorAll(`[data-activity="${activity.replace(/"/g, '&quot;')}"]`).forEach((c) => c.classList.toggle("active"));
  document.querySelector("details").open = true;
  scheduleInstantSearch(0);
}
window.toggleActivityChip = toggleActivityChip;

// ───────────────────────────────────────────────────────────────────────────
// Recent queries (localStorage)
// ───────────────────────────────────────────────────────────────────────────
const RQ_KEY = "canoe_recent_queries_v1";
function pushRecentQuery(q) {
  if (!q) return;
  const list = JSON.parse(localStorage.getItem(RQ_KEY) || "[]").filter((x) => x !== q);
  list.unshift(q);
  localStorage.setItem(RQ_KEY, JSON.stringify(list.slice(0, 8)));
  renderRecentQueries();
}
function renderRecentQueries() {
  const list = JSON.parse(localStorage.getItem(RQ_KEY) || "[]");
  if (!list.length) { $("#recent-queries-row").classList.add("hidden"); return; }
  $("#recent-queries-row").classList.remove("hidden");
  $("#recent-queries-chips").innerHTML = list.slice(0, 6).map((q) => {
    const safe = q.replace(/[\\'"`]/g, "");
    const truncated = q.slice(0, 40) + (q.length > 40 ? "…" : "");
    return `<button class="chip" data-q="${safe.replace(/"/g, '&quot;')}" onclick="rerunQuery(this.dataset.q)">${truncated}</button>`;
  }).join("");
}
function rerunQuery(q) { $("#nl-query").value = q; nlParse(); }
function clearRecentQueries() { localStorage.removeItem(RQ_KEY); renderRecentQueries(); }
window.rerunQuery = rerunQuery;
window.clearRecentQueries = clearRecentQueries;

// ───────────────────────────────────────────────────────────────────────────
// Taxonomy + fund dropdown
// ───────────────────────────────────────────────────────────────────────────
async function loadTaxonomy() {
  TAXONOMY = await api("/api/taxonomy");
  populateAssetClasses();
  renderFundDropdown();
  if (TAXONOMY.report_used) {
    $("#taxonomy-source").innerHTML =
      `Asset-class grouping from <code>${TAXONOMY.report_used}</code>. ` +
      `<a href="#" id="refresh-taxonomy" class="text-primary-700 hover:underline">Refresh from supporting data/</a>`;
    $("#refresh-taxonomy").addEventListener("click", refreshTaxonomy);
  }
}
function populateAssetClasses() {
  const sel = $("#f-asset-class");
  sel.innerHTML = "";
  for (const ac of TAXONOMY.asset_classes) {
    const total = ac.sub_classes.reduce((n, sc) => n + sc.funds.length, 0);
    if (!total) continue;
    const opt = document.createElement("option");
    opt.value = ac.name;
    opt.textContent = `${ac.name} (${total})`;
    sel.appendChild(opt);
  }
}
function renderFundDropdown() {
  if (!TAXONOMY) return;
  const sel = $("#f-fund");
  const prevSel = new Set(Array.from(sel.selectedOptions).map((o) => o.value));
  sel.innerHTML = "";
  const wantedClasses = new Set(Array.from($("#f-asset-class").selectedOptions).map((o) => o.value));
  const wantedManagers = MANAGER_FILTER;

  // Flatten the tree into [{id, name, manager, ac, sc}] so we can re-axis cleanly.
  const flat = [];
  for (const ac of TAXONOMY.asset_classes) {
    if (wantedClasses.size && !wantedClasses.has(ac.name)) continue;
    for (const sc of ac.sub_classes) {
      for (const f of sc.funds) {
        const mgr = f.manager || null;
        if (wantedManagers.size && (!mgr || !wantedManagers.has(mgr))) continue;
        flat.push({ ...f, ac: ac.name, sc: sc.name, manager: mgr });
      }
    }
  }

  // Group either by Asset Class · Sub-Class (default) or by Manager.
  const groups = new Map();
  for (const f of flat) {
    const key = GROUP_BY === "manager"
      ? (f.manager || "Unassigned")
      : (f.sc ? `${f.ac}  ·  ${f.sc}` : f.ac);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(f);
  }

  // Stable order: by-class follows taxonomy order; by-manager follows fund-count desc.
  const orderedKeys = GROUP_BY === "manager"
    ? Array.from(groups.keys()).sort((a, b) => {
        if (a === "Unassigned") return 1;
        if (b === "Unassigned") return -1;
        return groups.get(b).length - groups.get(a).length || a.localeCompare(b);
      })
    : Array.from(groups.keys());

  let total = 0;
  for (const key of orderedKeys) {
    const funds = groups.get(key);
    if (!funds.length) continue;
    const og = document.createElement("optgroup");
    og.label = key;
    for (const f of funds) {
      const opt = document.createElement("option");
      opt.value = f.id;
      opt.textContent = smartTitleCase(f.name);
      opt.dataset.fundId = f.id;
      if (f.member_count > 1) opt.dataset.collapsed = "true";
      if (prevSel.has(f.id)) opt.selected = true;
      og.appendChild(opt);
      total++;
    }
    sel.appendChild(og);
  }

  const filterBits = [];
  if (wantedClasses.size) filterBits.push("class");
  if (wantedManagers.size) filterBits.push(`${wantedManagers.size} manager${wantedManagers.size === 1 ? "" : "s"}`);
  $("#fund-count-hint").textContent =
    `${total} ${total === 1 ? "entry" : "entries"} visible${filterBits.length ? " · filtered by " + filterBits.join(", ") : ""}`;
}

// ───────────────────────────────────────────────────────────────────────────
// Manager sidebar + group-by toggle
// ───────────────────────────────────────────────────────────────────────────
async function loadManagers() {
  try {
    MANAGERS = await api("/api/managers");
  } catch (e) {
    MANAGERS = { managers: [], unassigned_count: 0, total_with_manager: 0 };
  }
  renderManagerSidebar();
}

// ─── USER CONTRIBUTION SLOT ──────────────────────────────────────────────────
// What should the "By manager" sidebar look like when most funds still have NO
// manager override? (Likely state right after the user finishes fund_groups.csv —
// they may have set fund_group on lots of records but only manager on a few.)
//
// Default: hide the entire card when zero managers are configured. Show an
// "Unassigned (N)" chip alongside real managers once at least one manager exists,
// so the user can SEE which funds still need a manager assigned.
//
// Trade-offs to consider:
//   - Always-visible card (even when empty) feels noisy during rollout but is
//     a useful nag.
//   - Hiding "Unassigned" keeps the chip list clean but obscures progress.
//   - You could also surface a "X% of funds have a manager" coverage stat to
//     give the team a visible progress bar.
//
// `data` shape:  { managers: [{ manager, fund_count, fund_group_count, fund_ids }],
//                  unassigned_count, total_with_manager }
// Return:  HTML string for the inside of #manager-chips, plus optional summary text
//          assigned to #manager-summary. Setting both empty hides the card.
// ─────────────────────────────────────────────────────────────────────────────
function buildManagerSidebar(data) {
  if (!data.managers.length) {
    return { chipsHTML: "", summary: "", visible: false };
  }
  const chips = data.managers.map((m) => {
    const selected = MANAGER_FILTER.has(m.manager);
    const cls = selected
      ? "bg-primary-600 text-white border-primary-600"
      : "bg-white text-primary-700 border-primary-200 hover:bg-primary-50";
    const safe = m.manager.replace(/"/g, '&quot;');
    return `<button type="button" data-mgr="${safe}" class="${cls} border rounded-full px-2.5 py-0.5 text-[11px] font-medium transition">${m.manager} <span class="opacity-70">${m.fund_count}</span></button>`;
  });
  if (data.unassigned_count > 0) {
    chips.push(`<button type="button" data-mgr="__unassigned__" class="bg-white text-primary-400 border-dashed border-primary-200 border rounded-full px-2.5 py-0.5 text-[11px] italic" title="Funds with no manager override yet">Unassigned ${data.unassigned_count}</button>`);
  }
  return {
    chipsHTML: chips.join(""),
    summary: `${data.managers.length} manager${data.managers.length === 1 ? "" : "s"} · ${data.total_with_manager} funds`,
    visible: true,
  };
}

function renderManagerSidebar() {
  if (!MANAGERS) return;
  const card = $("#manager-card");
  const built = buildManagerSidebar(MANAGERS);
  if (!built.visible) { card.classList.add("hidden"); return; }
  card.classList.remove("hidden");
  $("#manager-summary").textContent = built.summary;
  const chips = $("#manager-chips");
  chips.innerHTML = built.chipsHTML;
  chips.querySelectorAll("button[data-mgr]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const name = btn.dataset.mgr;
      if (name === "__unassigned__") return;   // (informational chip — no filter action)
      if (MANAGER_FILTER.has(name)) MANAGER_FILTER.delete(name);
      else MANAGER_FILTER.add(name);
      renderManagerSidebar();
      renderFundDropdown();
    });
  });
}

function attachGroupByToggle() {
  const btnClass = $("#group-by-class");
  const btnMgr = $("#group-by-manager");
  const apply = () => {
    const isClass = GROUP_BY === "class";
    btnClass.className = `px-2 py-0.5 ${isClass ? "bg-primary-600 text-white" : "bg-white text-primary-700 hover:bg-primary-50"}`;
    btnMgr.className   = `px-2 py-0.5 ${!isClass ? "bg-primary-600 text-white" : "bg-white text-primary-700 hover:bg-primary-50"}`;
  };
  btnClass.addEventListener("click", () => { GROUP_BY = "class";   apply(); renderFundDropdown(); });
  btnMgr  .addEventListener("click", () => { GROUP_BY = "manager"; apply(); renderFundDropdown(); });
  apply();
}
async function refreshTaxonomy(ev) {
  ev?.preventDefault();
  const node = $("#taxonomy-source");
  node.innerHTML = "Re-parsing report…";
  try {
    const r = await api("/api/taxonomy/refresh", { method: "POST" });
    await loadTaxonomy();
    await loadManagers();
    node.innerHTML += ` · ${r.matched_count}/${r.parsed_count} funds matched`;
  } catch (e) {
    node.innerHTML = "refresh failed: " + e.message;
  }
}

// ───────────────────────────────────────────────────────────────────────────
// Fund hover tooltip — listens on the fund <select> and looks up per-option stats
// ───────────────────────────────────────────────────────────────────────────
async function loadFundStats(id) {
  if (FUND_STATS_CACHE.has(id)) return FUND_STATS_CACHE.get(id);
  try {
    const data = await api(`/api/fund-stats/${id}`);
    FUND_STATS_CACHE.set(id, data);
    return data;
  } catch { return null; }
}
function attachFundHover() {
  const sel = $("#f-fund");
  let hoveredId = null;
  sel.addEventListener("mousemove", async (e) => {
    const opt = e.target.tagName === "OPTION" ? e.target : null;
    if (!opt || !opt.dataset?.fundId) { hideTooltip(); return; }
    const id = opt.dataset.fundId;
    if (id !== hoveredId) {
      hoveredId = id;
      const data = await loadFundStats(id);
      if (data) showTooltip(opt.textContent, data, e);
    } else {
      positionTooltip(e);
    }
  });
  sel.addEventListener("mouseleave", () => { hoveredId = null; hideTooltip(); });
  // Also show stats when a fund is freshly selected (more reliable than hover on options).
  sel.addEventListener("change", async (e) => {
    const lastOpt = Array.from(sel.selectedOptions).slice(-1)[0];
    if (!lastOpt?.dataset?.fundId) { hideTooltip(); return; }
    const data = await loadFundStats(lastOpt.dataset.fundId);
    if (data) {
      const rect = sel.getBoundingClientRect();
      showTooltip(lastOpt.textContent, data, { clientX: rect.right - 10, clientY: rect.top + 30 });
    }
  });
}
function showTooltip(name, data, ev) {
  $("#ft-name").textContent = name;
  const last = data.last_received ? `last received ${data.last_received}` : "no recent docs";
  $("#ft-summary").textContent = `${data.doc_count.toLocaleString()} document${data.doc_count === 1 ? "" : "s"} · ${last}`;
  $("#ft-types").innerHTML = (data.doc_types || []).slice(0, 5).map(([t, n]) =>
    `<li class="flex justify-between"><span class="text-primary-700">${t}</span><span class="stat-num font-semibold text-primary-800">${n}</span></li>`
  ).join("") || '<li class="text-primary-400 italic">No type breakdown yet.</li>';
  $("#fund-tooltip").classList.remove("hidden");
  positionTooltip(ev);
}
function positionTooltip(ev) {
  const tip = $("#fund-tooltip");
  const w = tip.offsetWidth || 280;
  const h = tip.offsetHeight || 200;
  const x = Math.min(ev.clientX + 14, window.innerWidth - w - 8);
  const y = Math.min(ev.clientY + 14, window.innerHeight - h - 8);
  tip.style.left = `${x}px`;
  tip.style.top  = `${y}px`;
}
function hideTooltip() { $("#fund-tooltip").classList.add("hidden"); }

// ───────────────────────────────────────────────────────────────────────────
// Schemes / entities / accounts / doc types
// ───────────────────────────────────────────────────────────────────────────
async function loadSchemes() {
  const list = await api("/api/schemes");
  $("#scheme").innerHTML = list.map((s) => `<option value="${s.key}">${s.label}</option>`).join("");
}

const DEST_KEY = "canoe_destination_v1";
async function loadDestinations() {
  let dests;
  try { dests = await api("/api/destinations"); }
  catch { return; }
  const opts = [];
  if (dests.local?.available) opts.push({ value: "local", label: "📁 Local only", path: dests.local.path });
  if (dests.sharepoint?.available) {
    opts.push({ value: "sharepoint", label: "☁️ SharePoint only", path: dests.sharepoint.path });
    opts.push({ value: "both", label: "📁 + ☁️ Both", path: `${dests.local.path}  +  ${dests.sharepoint.path}` });
  }
  const sel = $("#destination");
  sel.innerHTML = opts.map((o) => `<option value="${o.value}" data-path="${o.path}">${o.label}</option>`).join("");
  const saved = localStorage.getItem(DEST_KEY);
  if (saved && Array.from(sel.options).some((o) => o.value === saved)) sel.value = saved;
  sel.addEventListener("change", () => {
    localStorage.setItem(DEST_KEY, sel.value);
    updateDestHint();
  });
  updateDestHint();
  // If SharePoint isn't configured, drop a tiny inline note so the user knows why only Local is shown.
  if (!dests.sharepoint?.available) {
    $("#dest-hint").innerHTML += ` &middot; <span class="text-primary-400 italic">SharePoint hidden — set <code>SHAREPOINT_ROOT</code> in <code>.env</code> to enable.</span>`;
  }
}
function updateDestHint() {
  const opt = $("#destination").selectedOptions[0];
  if (!opt) return;
  const path = opt.dataset.path || "";
  $("#dest-hint").innerHTML = `Files go to <code class="text-primary-700">${path}</code>. Existing files at the destination are skipped.`;
}
async function loadEntities() {
  const r = await api("/api/entities?per_page=200");
  const list = Array.isArray(r) ? r : (r.data || []);
  $("#f-entity").innerHTML = list.map((o) => `<option value="${o.id}">${o.name || o.id}</option>`).join("");
}
async function loadAccounts() {
  const r = await api("/api/accounts?per_page=200");
  const list = Array.isArray(r) ? r : (r.data || []);
  $("#f-account").innerHTML = list.map((o) => `<option value="${o.id}">${o.name || o.id}</option>`).join("");
}
async function loadActivities() {
  try {
    const r = await api("/api/activities");
    ACTIVITIES = r.groups || [];
  } catch { ACTIVITIES = []; }
}

async function loadDocTypesSelect() {
  ALL_DOC_TYPES = await api("/api/types");
  renderDocTypeFilter();
}

function renderDocTypeFilter() {
  const sel = $("#f-doctype");
  const prevSel = new Set(Array.from(sel.selectedOptions).map((o) => o.value));
  sel.innerHTML = "";

  const curated = new Set();
  ACTIVITIES.forEach((g) => (g.tags || []).forEach((t) => curated.add(t)));

  // Default view: 5 optgroups (the consolidated activities), each holding only its curated tags.
  for (const g of ACTIVITIES) {
    const og = document.createElement("optgroup");
    og.label = g.group;
    for (const tag of g.tags || []) {
      const opt = document.createElement("option");
      opt.value = tag;
      opt.textContent = tag;
      if (prevSel.has(tag)) opt.selected = true;
      og.appendChild(opt);
    }
    sel.appendChild(og);
  }

  // "Show all" tucks every other Canoe doc-type into a final "Other doc types" optgroup.
  if (SHOW_ALL_DOCTYPES) {
    const og = document.createElement("optgroup");
    og.label = "Other doc types";
    for (const t of ALL_DOC_TYPES) {
      const name = t.document_type || t.name;
      if (!name || curated.has(name)) continue;
      const opt = document.createElement("option");
      opt.value = name;
      opt.textContent = `${name}${t.category ? "  ·  " + t.category : ""}`;
      if (prevSel.has(name)) opt.selected = true;
      og.appendChild(opt);
    }
    if (og.children.length) sel.appendChild(og);
  }

  const totalCurated = curated.size;
  const totalAll = ALL_DOC_TYPES.length;
  $("#doctype-hint").textContent = SHOW_ALL_DOCTYPES
    ? `${totalCurated} curated + ${Math.max(0, totalAll - totalCurated)} other`
    : `${totalCurated} curated types · toggle to see all ${totalAll}`;
}

function attachDocTypeToggle() {
  const cb = $("#show-all-doctypes");
  if (!cb) return;
  cb.addEventListener("change", () => {
    SHOW_ALL_DOCTYPES = cb.checked;
    renderDocTypeFilter();
  });
}

// ───────────────────────────────────────────────────────────────────────────
// Search / results / filters
// ───────────────────────────────────────────────────────────────────────────
function filtersFromForm() {
  const f = {};
  const fund = Array.from($("#f-fund").selectedOptions).map((o) => o.value); if (fund.length) f.fund_id = fund.join(",");
  const dt = Array.from($("#f-doctype").selectedOptions).map((o) => o.value); if (dt.length) f.document_type = dt.join(",");
  const ent = Array.from($("#f-entity").selectedOptions).map((o) => o.value); if (ent.length) f.investment_entity_id = ent.join(",");
  const acc = Array.from($("#f-account").selectedOptions).map((o) => o.value); if (acc.length) f.account_id = acc.join(",");
  const ds = $("#f-data-start").value; if (ds) f.data_date_start = ds;
  const de = $("#f-data-end").value; if (de) f.data_date_end = de;
  const st = $("#f-status").value; if (st) f.document_status = st;
  const sp = $("#f-sponsor").value.trim(); if (sp) f.fund_sponsor = sp;
  return f;
}
function renderActiveFilters(f) {
  const entries = Object.entries(f).filter(([k]) => k !== "document_status");
  if (!entries.length) { $("#active-filters").innerHTML = ""; return; }
  $("#active-filters").innerHTML =
    '<span class="text-primary-500 mr-1">Active filters:</span>' +
    entries.map(([k, v]) => {
      const display = (v + "").length > 40 ? (v + "").slice(0, 40) + "…" : v;
      return `<code class="inline-block bg-primary-50 px-1.5 py-0.5 mr-1 mb-1 rounded text-primary-700">${k}=${display}</code>`;
    }).join("");
}

function scheduleInstantSearch(delayMs = 450) {
  clearTimeout(SEARCH_TIMER);
  SEARCH_TIMER = setTimeout(runSearch, delayMs);
}
async function runSearch() {
  const f = filtersFromForm();
  renderActiveFilters(f);
  const userSetFilters = Object.keys(f).filter((k) => k !== "document_status");
  if (!userSetFilters.length) {
    $("#results").innerHTML =
      '<div class="text-sm text-primary-500 italic px-4 py-8 text-center bg-primary-50/40 rounded-xl border border-primary-100/60">Pick at least one filter, click an asset class, or type a query above to see matching documents.</div>';
    $("#results-meta").textContent = "";
    return;
  }
  $("#results-meta").innerHTML = '<span class="inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-primary-500 animate-pulse"></span>searching…</span>';
  try {
    const resp = await api("/api/search", { method: "POST", body: JSON.stringify({ filters: f, page: 1, limit: 50 }) });
    const list = Array.isArray(resp.data) ? resp.data : (resp.data.data || []);
    const total = resp.headers?.total || resp.headers?.["x-total-count"] || list.length;
    $("#results-meta").textContent = `${list.length} shown · ~${total} total`;
    if (!list.length) {
      $("#results").innerHTML = '<div class="text-sm text-primary-500 italic px-4 py-8 text-center bg-primary-50/40 rounded-xl border border-primary-100/60">No documents matched.</div>';
    } else {
      $("#results").innerHTML = list.map((d) => {
        const alloc = (d.allocations || [])[0] || {};
        return `<div class="doc-row fade-in">
          <div class="doc-title">${(d.name || d.original_file_name || d.id || '').replace(/</g, '&lt;')}</div>
          <div class="doc-meta">
            <span class="badge">${d.document_type || '—'}</span>
            <span>📂 ${smartTitleCase(alloc.investment || '—')}</span>
            ${alloc.data_date ? `<span>📅 ${alloc.data_date}</span>` : ''}
            ${alloc.entity ? `<span>🏢 ${alloc.entity}</span>` : ''}
            <span class="text-primary-400">${(d.uploaded || '').slice(0, 10)}</span>
          </div>
        </div>`;
      }).join("");
    }
  } catch (e) {
    $("#results-meta").textContent = "";
    $("#results").innerHTML = `<div class="text-sm text-red-700 italic px-4 py-3 bg-red-50 rounded-xl border border-red-200">Search failed: ${e.message}</div>`;
  }
}

// ───────────────────────────────────────────────────────────────────────────
// NL parse
// ───────────────────────────────────────────────────────────────────────────
async function nlParse() {
  const q = $("#nl-query").value.trim();
  if (!q) return;
  pushRecentQuery(q);
  $("#results-meta").innerHTML = '<span class="inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-primary-500 animate-pulse"></span>parsing…</span>';
  try {
    const { filters } = await api("/api/nl", { method: "POST", body: JSON.stringify({ query: q }) });
    applyParsedFilters(filters);
    scheduleInstantSearch(0);
  } catch (e) {
    // Distinguish "Anthropic is overloaded" (HTTP 503 -> friendly amber banner) from
    // actual parse errors (HTTP 400 -> red banner with details).
    const msg = String(e.message || e);
    const overloaded = msg.includes("503") || msg.toLowerCase().includes("overloaded");
    const cls = overloaded ? "bg-amber-50 border-amber-300 text-amber-900" : "bg-red-50 border-red-200 text-red-800";
    const icon = overloaded ? "⚠️" : "❌";
    const friendly = overloaded
      ? "Anthropic is overloaded right now. Wait ~30 seconds and click Parse again, or switch ANTHROPIC_MODEL to claude-sonnet-4-6 in .env to reduce hit rate."
      : "Parse failed: " + msg.replace(/^4\d\d\s+Bad\s+Request:\s*/i, "").replace(/^\{.*?"detail":"|"\}$/g, "").slice(0, 300);
    $("#results-meta").textContent = "";
    $("#results").innerHTML = `<div class="border rounded-xl p-3 text-sm ${cls}"><span class="text-base mr-1">${icon}</span>${friendly}</div>`;
  }
}
function applyParsedFilters(parsed) {
  if (parsed.data_date_start) $("#f-data-start").value = parsed.data_date_start;
  if (parsed.data_date_end) $("#f-data-end").value = parsed.data_date_end;
  if (parsed.fund_sponsor) $("#f-sponsor").value = parsed.fund_sponsor;
  if (parsed.document_status) {
    const opt = Array.from($("#f-status").options).find((o) => o.value === parsed.document_status);
    if (opt) $("#f-status").value = parsed.document_status;
  }
  const setMulti = (sel, csv) => {
    if (!csv) return;
    const wanted = new Set(String(csv).split(",").map((s) => s.trim()));
    Array.from(sel.options).forEach((o) => { o.selected = wanted.has(o.value) || wanted.has(o.textContent.split("  ·")[0]); });
  };
  setMulti($("#f-fund"), parsed.fund_id);
  setMulti($("#f-doctype"), parsed.document_type);
  setMulti($("#f-entity"), parsed.investment_entity_id);
  setMulti($("#f-account"), parsed.account_id);
  document.querySelector("details").open = true;
}

// ───────────────────────────────────────────────────────────────────────────
// Voice — continuous mode with live interim transcript display.
// You see your words appear in the search box AS you speak, can stop manually
// when done, and review/edit the transcript before hitting Parse.
// ───────────────────────────────────────────────────────────────────────────
function setMicHint(text, kind = "info") {
  let hint = document.getElementById("mic-hint");
  if (!hint) {
    hint = document.createElement("div");
    hint.id = "mic-hint";
    hint.className = "text-[11px] mt-2 italic";
    $("#nl-query").parentElement.parentElement.insertBefore(hint, $("#nl-query").parentElement.nextSibling);
  }
  hint.textContent = text || "";
  hint.style.color = kind === "err" ? "#dc2626" : kind === "live" ? "#dc2626" : "#5fac7c";
}

// Pretty label for the language pill shown after recording.
const LANG_LABELS = {
  en: "🇺🇸 English", hi: "🇮🇳 Hindi", ur: "🇵🇰 Urdu",
  ja: "🇯🇵 Japanese", fr: "🇫🇷 French", he: "🇮🇱 Hebrew", es: "🇪🇸 Spanish",
};
function languagePill(code) {
  const short = (code || "en").split("-")[0].toLowerCase();
  return LANG_LABELS[short] || `🌐 ${code || "unknown"}`;
}

const MIC_LANG_KEY = "canoe_mic_lang_v1";

function initMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    $("#mic-btn").disabled = true;
    $("#mic-btn").title = "Voice not supported in this browser (use Chrome or Edge)";
    return;
  }
  const rec = new SR();
  rec.interimResults = true;
  rec.continuous = true;
  rec.maxAlternatives = 1;

  // Restore last-used language, then persist on change.
  const savedLang = localStorage.getItem(MIC_LANG_KEY);
  if (savedLang && Array.from($("#mic-lang").options).some((o) => o.value === savedLang)) {
    $("#mic-lang").value = savedLang;
  }
  $("#mic-lang").addEventListener("change", () => localStorage.setItem(MIC_LANG_KEY, $("#mic-lang").value));

  let listening = false;
  let finalTranscript = "";
  let activeLang = $("#mic-lang").value || "en-US";

  $("#mic-btn").addEventListener("click", (e) => {
    // Easter egg: Shift+click toggles the (hidden) language picker so the user can
    // surprise an audience with the multilingual demo. Not advertised in the UI.
    if (e.shiftKey) {
      const picker = $("#mic-lang");
      picker.classList.toggle("hidden");
      if (!picker.classList.contains("hidden")) {
        picker.focus();
        setMicHint("🌐 Language picker revealed — pick a language, then click the mic.", "info");
      } else {
        setMicHint("", "info");
      }
      return; // don't start/stop recording on this click
    }
    if (listening) { rec.stop(); return; }
    activeLang = $("#mic-lang").value || "en-US";
    rec.lang = activeLang;
    finalTranscript = "";
    $("#nl-query").value = "";
    try { rec.start(); }
    catch (e) { setMicHint("Mic start failed: " + e.message, "err"); }
  });

  rec.onstart = () => {
    listening = true;
    $("#mic-btn").classList.add("recording");
    $("#mic-btn").title = "Listening — click to stop";
    setMicHint(`Listening in ${languagePill(activeLang)} … speak, then click the mic to stop.`, "live");
  };

  rec.onend = async () => {
    listening = false;
    $("#mic-btn").classList.remove("recording");
    $("#mic-btn").title = "Speak your query (Chrome/Edge)";
    const raw = (finalTranscript || $("#nl-query").value).trim();
    if (!raw) {
      setMicHint("Nothing transcribed. Try again, speak louder, or type instead.", "err");
      return;
    }
    $("#nl-query").value = raw;
    setMicHint(`Translating from ${languagePill(activeLang)} with Opus 4.7…`, "live");
    try {
      const { cleaned_query, detected_language } = await api("/api/voice", {
        method: "POST",
        body: JSON.stringify({ query: raw, language: activeLang }),
      });
      $("#nl-query").value = cleaned_query;
      const detected = languagePill(detected_language);
      if (cleaned_query.trim().toLowerCase() === raw.trim().toLowerCase()) {
        setMicHint(`${detected} · Heard: "${cleaned_query}". Review and click Parse when ready.`, "info");
      } else {
        setMicHint(`${detected} · Raw: "${raw}" → "${cleaned_query}". Review, edit if needed, then click Parse.`, "info");
      }
    } catch (e) {
      setMicHint("Cleanup failed: " + e.message + ". Edit manually and click Parse.", "err");
    }
  };

  rec.onresult = (ev) => {
    let interim = "";
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const transcript = ev.results[i][0].transcript;
      if (ev.results[i].isFinal) finalTranscript += transcript + " ";
      else interim += transcript;
    }
    $("#nl-query").value = (finalTranscript + interim).trim();
  };

  rec.onerror = (ev) => {
    listening = false;
    $("#mic-btn").classList.remove("recording");
    if (ev.error === "no-speech") setMicHint("No speech detected — try again.", "err");
    else if (ev.error === "not-allowed") setMicHint("Mic permission denied. Allow microphone access in browser settings.", "err");
    else if (ev.error === "language-not-supported") setMicHint(`Browser STT doesn't support ${languagePill(activeLang)} on this OS. Try a different language or another browser.`, "err");
    else setMicHint("Mic error: " + ev.error, "err");
  };
}

// ───────────────────────────────────────────────────────────────────────────
// Instant search bindings — re-run on any filter change
// ───────────────────────────────────────────────────────────────────────────
function initInstantSearch() {
  ["#f-asset-class","#f-fund","#f-doctype","#f-entity","#f-account","#f-data-start","#f-data-end","#f-status","#f-sponsor"].forEach((sel) => {
    const el = $(sel);
    if (!el) return;
    const handler = () => {
      if (sel === "#f-asset-class") renderFundDropdown();
      scheduleInstantSearch();
    };
    el.addEventListener("change", handler);
    if (el.tagName === "INPUT") el.addEventListener("input", handler);
  });
  $("#nl-parse").addEventListener("click", nlParse);
  $("#nl-query").addEventListener("keydown", (e) => { if (e.key === "Enter") nlParse(); });
}

// ───────────────────────────────────────────────────────────────────────────
// Download
// ───────────────────────────────────────────────────────────────────────────
$("#btn-download").addEventListener("click", async () => {
  const f = filtersFromForm();
  const scheme = $("#scheme").value;
  const btn = $("#btn-download");
  btn.disabled = true;
  $("#download-summary").innerHTML = '<div class="summary-card"><span class="inline-flex items-center gap-2"><span class="w-2 h-2 rounded-full bg-primary-500 animate-pulse"></span>Downloading… ZIP fetches up to 100 docs per page.</span></div>';
  try {
    const destination = $("#destination").value || "local";
    const r = await api("/api/download", { method: "POST", body: JSON.stringify({ filters: f, scheme, destination, max_pages: 10 }) });
    const fallbacks = (r.files || []).filter((f) => f.destination === "local-fallback");
    const cls = r.failed > 0 ? "err" : (fallbacks.length > 0 ? "warn" : "");
    let html = `<div class="summary-card ${cls}">`;
    if (fallbacks.length > 0) {
      // Inline amber banner — SharePoint had problems but we saved everything locally.
      html += `<div class="mb-3 p-3 bg-amber-50 border border-amber-300 rounded-lg text-amber-900 text-sm">
        <div class="flex items-start gap-2">
          <span class="text-lg leading-none">⚠️</span>
          <div>
            <strong>${fallbacks.length} file${fallbacks.length === 1 ? "" : "s"} couldn't reach SharePoint</strong> — saved to your local <code class="bg-amber-100 px-1 rounded">downloads/</code> folder instead.
            <details class="mt-1.5"><summary class="cursor-pointer text-xs underline">Show details</summary>
              <ul class="mt-1.5 ml-4 text-[11px] font-mono">${fallbacks.slice(0, 50).map((f) => `<li>${f.path} <span class="text-amber-700">— ${f.fallback_reason || "unknown reason"}</span></li>`).join("")}</ul>
            </details>
          </div>
        </div>
      </div>`;
    }
    html += `<div class="text-base"><strong>Downloaded ${r.downloaded}</strong> · skipped ${r.skipped} · failed ${r.failed}</div>`;
    const destLabels = (r.destinations || []).map((d) => `${d.label}: <code>${d.root}</code>`).join(" · ");
    html += `<div class="text-[11px] text-primary-600 mt-1">${destLabels || "Root: <code>" + r.download_root + "</code>"}</div>`;
    if (r.files?.length) {
      html += `<details class="mt-3"><summary>Downloaded files (${r.files.length})</summary><ul>` +
        r.files.slice(0, 100).map((f) => `<li>${f.destination ? `<span class="text-[10px] uppercase tracking-wider text-primary-500">[${f.destination}]</span> ` : ""}${f.path}</li>`).join("") + "</ul></details>";
    }
    if (r.skipped_files?.length) {
      html += `<details class="mt-2"><summary>Skipped — already on disk (${r.skipped_files.length})</summary><ul>` +
        r.skipped_files.slice(0, 100).map((f) => `<li>${f.path}</li>`).join("") + "</ul></details>";
    }
    if (r.failures?.length) {
      html += `<details open class="mt-2"><summary>Failures (${r.failures.length})</summary><ul>` +
        r.failures.map((f) => `<li>${f.id || f.page || "?"}: ${f.error}</li>`).join("") + "</ul></details>";
    }
    html += "</div>";
    $("#download-summary").innerHTML = html;
    if (r.downloaded >= 50) celebrate();
  } catch (e) {
    $("#download-summary").innerHTML = `<div class="summary-card err">Download failed: ${e.message}</div>`;
  } finally {
    btn.disabled = false;
  }
});

function celebrate() {
  if (!window.confetti) return;
  const end = Date.now() + 1400;
  const colors = ["#006d3b", "#3d9261", "#8bc7a1", "#bfa066", "#3a8a96"];
  (function frame() {
    confetti({ particleCount: 6, angle: 60,  spread: 55, origin: { x: 0,   y: 0.7 }, colors });
    confetti({ particleCount: 6, angle: 120, spread: 55, origin: { x: 1,   y: 0.7 }, colors });
    if (Date.now() < end) requestAnimationFrame(frame);
  })();
}

// ───────────────────────────────────────────────────────────────────────────
// Boot
// ───────────────────────────────────────────────────────────────────────────
async function boot() {
  try { await api("/api/health"); setHealth(true); }
  catch { setHealth(false); return; }

  // Schemes can populate without other data, the rest run concurrently.
  loadSchemes();
  loadDestinations();
  loadEntities();
  loadAccounts();
  loadFacts();
  loadRecentActivity();

  // Activities must load before the doc-type dropdown so it can group.
  await loadActivities();
  loadDocTypesSelect();
  attachDocTypeToggle();

  // Stats first since it feeds the chips + chart.
  await loadStatsAndChart();
  renderDocTypeChips();

  // Taxonomy unlocks the fund dropdown.
  await loadTaxonomy();
  attachFundHover();
  attachGroupByToggle();
  loadManagers();  // fire-and-forget — sidebar renders when ready

  renderRecentQueries();
  setReflection();
  initMic();
  initInstantSearch();
}

// ───────────────────────────────────────────────────────────────────────────
// Login gate — keys live ONLY in this browser's localStorage + the local
// uvicorn process memory. Never written to disk in the shared folder.
// ───────────────────────────────────────────────────────────────────────────
const AUTH_KEY = "canoe_creds_v1";

function loadSavedCreds() {
  try { return JSON.parse(localStorage.getItem(AUTH_KEY) || "null"); }
  catch { return null; }
}

function showAuthError(msg) {
  const el = $("#auth-error");
  el.textContent = msg;
  el.classList.remove("hidden");
}

function hideAuthError() {
  $("#auth-error").classList.add("hidden");
}

function initAuthGate() {
  // Pre-fill from localStorage if available.
  const saved = loadSavedCreds();
  if (saved) {
    $("#auth-canoe-id").value = saved.canoe_client_id || "";
    $("#auth-canoe-secret").value = saved.canoe_client_secret || "";
    $("#auth-anthropic-key").value = saved.anthropic_api_key || "";
  }

  $("#auth-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAuthError();
    const cid = $("#auth-canoe-id").value.trim();
    const csec = $("#auth-canoe-secret").value.trim();
    const akey = $("#auth-anthropic-key").value.trim();
    if (!cid || !csec || !akey) { showAuthError("All three keys are required."); return; }

    const btn = $("#auth-submit");
    btn.disabled = true;
    btn.textContent = "Validating against Canoe + Anthropic…";
    try {
      const r = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ canoe_client_id: cid, canoe_client_secret: csec, anthropic_api_key: akey }),
      });
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        const errs = body.detail?.errors || [body.detail || (r.status + " " + r.statusText)];
        showAuthError(Array.isArray(errs) ? errs.join(" · ") : errs);
        return;
      }
      // Persist to localStorage if remember-me is checked; otherwise wipe.
      if ($("#auth-remember").checked) {
        localStorage.setItem(AUTH_KEY, JSON.stringify({ canoe_client_id: cid, canoe_client_secret: csec, anthropic_api_key: akey }));
      } else {
        localStorage.removeItem(AUTH_KEY);
      }
      // Unlock the UI and boot.
      $("#auth-gate").style.display = "none";
      boot();
    } catch (e) {
      showAuthError("Network error: " + e.message + ". Is the backend running on localhost:8770?");
    } finally {
      btn.disabled = false;
      btn.textContent = "Continue →";
    }
  });

  $("#auth-canoe-id").focus();
}

initAuthGate();
