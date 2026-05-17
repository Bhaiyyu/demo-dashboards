// canoe-demo-shim.js — intercepts all /api/* calls and serves baked demo data.
(function() {
  if (typeof CANOE_DEMO_DATA === 'undefined') {
    console.error('canoe-demo-shim: CANOE_DEMO_DATA not loaded');
    return;
  }
  const DATA = CANOE_DEMO_DATA;

  // Inject feedback styles for the Parse button click so the user gets
  // an immediate visual signal that the click registered.
  const fbStyle = document.createElement('style');
  fbStyle.textContent = `
    #nl-parse {
      transition: background-color .18s ease, transform .12s ease, box-shadow .18s ease;
    }
    #nl-parse:hover {
      filter: brightness(1.08);
    }
    #nl-parse:active {
      transform: scale(0.96);
    }
    #nl-parse.parsing {
      background: #2563eb !important;
      color: #fff !important;
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.35);
      animation: parsePulse 0.9s ease-in-out infinite;
    }
    #nl-parse.parsed-ok {
      background: #16a34a !important;
      color: #fff !important;
      box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.35);
    }
    @keyframes parsePulse {
      0%   { box-shadow: 0 0 0 0px rgba(37, 99, 235, 0.5); }
      50%  { box-shadow: 0 0 0 8px rgba(37, 99, 235, 0.0); }
      100% { box-shadow: 0 0 0 0px rgba(37, 99, 235, 0.5); }
    }
  `;
  document.head.appendChild(fbStyle);

  function jsonResponse(body, extraHeaders = {}) {
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: {'Content-Type': 'application/json', ...extraHeaders},
    });
  }

  function parseUrl(url) {
    const u = new URL(url, location.origin);
    return { path: u.pathname, params: u.searchParams };
  }

  function paginate(list, page, perPage) {
    page = parseInt(page || '1', 10);
    perPage = parseInt(perPage || '100', 10);
    const start = (page - 1) * perPage;
    return list.slice(start, start + perPage);
  }

  // Filter the document list according to /api/search filter semantics
  function applySearchFilters(docs, filters) {
    let out = docs;
    const f = filters || {};
    if (f.document_type) {
      const types = Array.isArray(f.document_type) ? f.document_type : String(f.document_type).split(',');
      const set = new Set(types.map(t => t.trim()).filter(Boolean));
      if (set.size) out = out.filter(d => set.has(d.document_type));
    }
    if (f.document_status) out = out.filter(d => d.document_status === f.document_status);
    if (f.fund_id) {
      const ids = Array.isArray(f.fund_id) ? f.fund_id : String(f.fund_id).split(',');
      const set = new Set(ids.map(s => s.trim()).filter(Boolean));
      if (set.size) out = out.filter(d => set.has(d.fund_id));
    }
    if (f.investment_id) {
      const ids = Array.isArray(f.investment_id) ? f.investment_id : String(f.investment_id).split(',');
      const set = new Set(ids.map(s => s.trim()).filter(Boolean));
      if (set.size) out = out.filter(d => (d.allocations || []).some(a => set.has(a.investment_id)));
    }
    if (f.entity_id) {
      const ids = Array.isArray(f.entity_id) ? f.entity_id : String(f.entity_id).split(',');
      const set = new Set(ids.map(s => s.trim()).filter(Boolean));
      if (set.size) out = out.filter(d => (d.allocations || []).some(a => set.has(a.entity_id)));
    }
    if (f.account_id) {
      const ids = Array.isArray(f.account_id) ? f.account_id : String(f.account_id).split(',');
      const set = new Set(ids.map(s => s.trim()).filter(Boolean));
      if (set.size) out = out.filter(d => (d.allocations || []).some(a => set.has(a.account_id)));
    }
    if (f.fund_sponsor) {
      const q = String(f.fund_sponsor).toLowerCase();
      out = out.filter(d => (d.fund_sponsor || '').toLowerCase().includes(q));
    }
    if (f.data_date_start) out = out.filter(d => d.data_date >= f.data_date_start);
    if (f.data_date_end)   out = out.filter(d => d.data_date <= f.data_date_end);
    if (f.file_upload_time_start) out = out.filter(d => d.uploaded >= f.file_upload_time_start);
    if (f.file_upload_time_end)   out = out.filter(d => d.uploaded <= f.file_upload_time_end);
    return out;
  }

  async function route(req) {
    const url = typeof req === 'string' ? req : req.url;
    const method = (typeof req === 'string' ? 'GET' : (req.method || 'GET')).toUpperCase();
    const { path, params } = parseUrl(url);

    // Auth — always succeed
    if (path === '/api/auth/status')   return jsonResponse({authenticated: true});
    if (path === '/api/auth/login')    return jsonResponse({authenticated: true, message: 'Demo mode'});
    if (path === '/api/auth/logout')   return jsonResponse({authenticated: false});
    if (path === '/api/health')        return jsonResponse({status: 'ok'});

    if (path === '/api/types')         return jsonResponse(DATA.types);
    if (path === '/api/stats')         return jsonResponse(DATA.stats);
    if (path === '/api/facts')         return jsonResponse(DATA.facts);
    if (path === '/api/schemes')       return jsonResponse(DATA.schemes);
    if (path === '/api/taxonomy')      return jsonResponse(DATA.taxonomy);
    if (path === '/api/activities')    return jsonResponse(DATA.activities);
    if (path === '/api/managers')      return jsonResponse(DATA.managers);
    if (path === '/api/destinations')  return jsonResponse(DATA.destinations);
    if (path === '/api/taxonomy/refresh') return jsonResponse({
      report_used: DATA.taxonomy.report_used,
      parsed_count: DATA.taxonomy.parsed_count,
      matched_count: DATA.taxonomy.matched_count,
      unmatched_count: 0, unmatched: [],
    });

    if (path === '/api/funds') {
      const out = paginate(DATA.funds, params.get('page'), params.get('per_page'));
      return jsonResponse({data: out});
    }
    if (path === '/api/entities') {
      const out = paginate(DATA.entities, params.get('page'), params.get('per_page'));
      return jsonResponse({data: out});
    }
    if (path === '/api/accounts') {
      const out = paginate(DATA.accounts, params.get('page'), params.get('per_page'));
      return jsonResponse({data: out});
    }
    if (path === '/api/recent') {
      const limit = parseInt(params.get('limit') || '10', 10);
      return jsonResponse(DATA.docs.slice(0, limit));
    }
    if (path.startsWith('/api/fund-stats/')) {
      const fid = path.split('/').pop();
      return jsonResponse(DATA.fund_stats[fid] || {total_docs: 0, by_type: {}, top_types: []});
    }
    if (path === '/api/search' && method === 'POST') {
      const body = req.body ? JSON.parse(typeof req.body === 'string' ? req.body : await req.text()) : {};
      const list = applySearchFilters(DATA.docs, body.filters || {});
      const limit = body.limit || 50;
      const page  = body.page || 1;
      const sliced = list.slice((page-1)*limit, page*limit);
      return jsonResponse({data: sliced, headers: {'x-total-count': String(list.length), total: list.length}});
    }
    if (path === '/api/nl' && method === 'POST') {
      // Improved NL parser: matches doc types, years, sponsors, AND fund names.
      // Handles digit -> Roman numeral conversion ("Lakeside Growth 5" -> "Lakeside Growth V").
      const body = JSON.parse(await req.text());
      const raw = (body.query || '').toString();
      const filters = {};

      // Normalize: lowercase, strip punctuation, replace digits with roman equivalents
      // so "lakeside growth 5" matches "Lakeside Growth V".
      const DIGIT_TO_ROMAN = {'1':'i','2':'ii','3':'iii','4':'iv','5':'v','6':'vi','7':'vii','8':'viii','9':'ix','10':'x'};
      function normalize(s) {
        return s.toLowerCase()
          .replace(/[.,;:!?'"()]/g, ' ')
          .replace(/\b(\d+)\b/g, (m, d) => DIGIT_TO_ROMAN[d] || d)
          .replace(/\s+/g, ' ')
          .trim();
      }
      const qNorm = normalize(raw);
      // Single-letter Roman numerals are kept as valid tokens so "Falcon Group V"
      // doesn't tie with "Falcon Group". Other single letters get filtered out.
      const ROMAN_1 = new Set(['i','v','x']);
      const isValidToken = t => t.length > 1 || ROMAN_1.has(t);
      const qTokens = new Set(qNorm.split(' ').filter(isValidToken));

      // -- 1. Doc type detection
      for (const t of DATA.types) {
        if (qNorm.includes(normalize(t.name))) {
          filters.document_type = (filters.document_type ? filters.document_type + ',' : '') + t.name;
        }
      }

      // -- 2. Year / quarter
      const yr = raw.match(/\b(20\d{2})\b/);
      const q14 = raw.match(/\bq([1-4])\s*(20\d{2})\b/i);
      if (q14) {
        const q = parseInt(q14[1], 10), y = q14[2];
        const startMonth = String((q-1)*3 + 1).padStart(2,'0');
        const endMonth   = String(q*3).padStart(2,'0');
        const endDay     = ['31','30','31'][q-1]; // approx month-end for quarter end
        filters.data_date_start = `${y}-${startMonth}-01`;
        filters.data_date_end   = `${y}-${endMonth}-${endDay}`;
      } else if (yr) {
        filters.data_date_start = yr[1] + '-01-01';
        filters.data_date_end   = yr[1] + '-12-31';
      }

      // -- 3. Fund-name fuzzy match. Score every fund by token overlap with the
      // query. The best-scoring fund wins if it shares at least 2 distinctive
      // tokens with the query (so a one-word match like "lakeside" alone isn't
      // enough to commit, but "lakeside growth v" is).
      const STOP = new Set(['fund','funds','all','the','for','from','of','show','me','get','please','documents','document','docs','doc']);
      let bestFund = null, bestScore = 0;
      for (const f of DATA.funds) {
        const tokens = normalize(f.name).split(' ').filter(t => isValidToken(t) && !STOP.has(t));
        if (!tokens.length) continue;
        let hits = 0;
        for (const t of tokens) if (qTokens.has(t)) hits++;
        // Bonus: bigram match (e.g. "lakeside growth" appearing as a phrase)
        if (tokens.length >= 2 && qNorm.includes(tokens.slice(0, 2).join(' '))) hits += 1;
        if (hits > bestScore) { bestScore = hits; bestFund = f; }
      }
      if (bestFund && bestScore >= 2) {
        // Frontend's applyParsedFilters() reads `fund_id` and feeds it into
        // the #f-fund <select>. The search filter pipeline in this shim
        // accepts either fund_id or investment_id, so set both for safety.
        filters.fund_id = bestFund.id;
        filters.investment_id = bestFund.id;
      }

      // -- 4. Sponsor mention (only if no specific fund matched)
      if (!filters.investment_id) {
        for (const s of DATA.sponsors) {
          const firstWord = normalize(s).split(' ')[0];
          if (firstWord && qTokens.has(firstWord)) {
            filters.fund_sponsor = s;
            break;
          }
        }
      }

      return jsonResponse({
        filters,
        catalog_used: {entities: DATA.entities.length, investments: DATA.funds.length},
        matched_fund: bestFund ? {id: bestFund.id, name: bestFund.name, score: bestScore} : null,
      });
    }
    if (path === '/api/voice' && method === 'POST') {
      const body = JSON.parse(await req.text());
      return jsonResponse({cleaned_query: body.query, detected_language: body.language || 'en-US'});
    }
    if (path === '/api/download' && method === 'POST') {
      // Echo the chosen destination back so the UI footer ("Root: ...") and
      // any future fallback banners render against realistic-looking paths.
      const body = req.body ? JSON.parse(typeof req.body === 'string' ? req.body : await req.text()) : {};
      const dest = body.destination || 'local';
      const dests = [];
      if (dest === 'local' || dest === 'both') dests.push({label: 'local', root: DATA.destinations.local.path});
      if (dest === 'sharepoint' || dest === 'both') dests.push({label: 'sharepoint', root: DATA.destinations.sharepoint.path});
      return jsonResponse({
        downloaded: 0, skipped: 0, failed: 0, files: [],
        download_root: DATA.destinations.local.path,
        destinations: dests,
        message: 'Downloads are disabled in the demo. Open the live app to download for real.',
      });
    }
    if (path === '/api/aliases/refresh' && method === 'POST') {
      return jsonResponse({funds_count: DATA.funds.length, entities: {}, investments: {}});
    }

    // Anything else: defer to real fetch (lets static assets, etc. still work)
    return ORIG_FETCH(req);
  }

  const ORIG_FETCH = window.fetch.bind(window);
  window.fetch = async function(input, init) {
    let url;
    if (typeof input === 'string') url = input;
    else if (input instanceof Request) url = input.url;
    else url = String(input);

    if (url.includes('/api/')) {
      const req = (init || typeof input !== 'string')
        ? new Request(input, init)
        : input;
      try { return await route(req); }
      catch (e) { console.error('Demo shim error:', e); }
    }
    return ORIG_FETCH(input, init);
  };

  // ─── Asset-class tree (Asset Class → Sub-class → Fund) ─────────────────
  // The structured filter has a flat asset-class multi-select; this adds the
  // hierarchical drill-down referenced by the canoe-guide step 5. Demo-only —
  // patches the page after boot() rather than touching the live frontend.
  function _esc(s) {
    return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  }
  function _triggerSearch() {
    if (typeof scheduleInstantSearch === 'function') scheduleInstantSearch(0);
    else if (typeof instantSearch === 'function') instantSearch();
  }
  function _flash(el) {
    el.classList.add('bg-amber-100');
    setTimeout(() => el.classList.remove('bg-amber-100'), 600);
  }
  function _selectFund(fundId) {
    const sel = document.getElementById('f-fund');
    if (!sel) return;
    [...sel.options].forEach(o => { o.selected = (String(o.value) === String(fundId)); });
    sel.dispatchEvent(new Event('change', {bubbles: true}));
    _triggerSearch();
  }
  function _selectAssetClass(acName) {
    const sel = document.getElementById('f-asset-class');
    if (!sel) return;
    [...sel.options].forEach(o => {
      // Option text is "Public Equity (24)" — match the prefix before " ("
      const label = (o.textContent || '').replace(/\s*\(\d+\)\s*$/, '').trim();
      o.selected = (label === acName);
    });
    sel.dispatchEvent(new Event('change', {bubbles: true}));
    _triggerSearch();
  }
  function _selectSubClass(acName, subName) {
    const ac = (DATA.taxonomy?.asset_classes || []).find(a => a.name === acName);
    const sc = ac && ac.sub_classes.find(s => s.name === subName);
    if (!sc) return;
    const ids = new Set(sc.funds.map(f => String(f.id)));
    const sel = document.getElementById('f-fund');
    if (!sel) return;
    [...sel.options].forEach(o => { o.selected = ids.has(String(o.value)); });
    sel.dispatchEvent(new Event('change', {bubbles: true}));
    _triggerSearch();
  }
  function injectAssetTree() {
    if (document.getElementById('asset-tree-card')) return;
    // Anchor: the structured filter <details> card. Insert tree right before it.
    const anchor = document.getElementById('f-asset-class')?.closest('details');
    if (!anchor) { setTimeout(injectAssetTree, 200); return; }
    const classes = (DATA.taxonomy?.asset_classes) || [];
    if (!classes.length) return;
    const html = [];
    html.push('<details id="asset-tree-card" class="bg-white border border-primary-100 rounded-xl shadow-sm mb-4" open>');
    html.push('<summary class="px-5 py-3 cursor-pointer select-none flex items-center gap-2 text-sm font-semibold text-primary-800">');
    html.push('<svg class="w-4 h-4 text-primary-600" viewBox="0 0 20 20" fill="currentColor"><path d="M3 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 6a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm1 5a1 1 0 100 2h12a1 1 0 100-2H4z"/></svg>');
    html.push('Browse by asset class');
    html.push('<span class="ml-auto text-[10px] font-normal text-primary-500 uppercase tracking-wider">Asset → sub-class → fund</span>');
    html.push('</summary>');
    html.push('<ul class="px-5 pb-4 text-sm space-y-1">');
    for (const ac of classes) {
      const total = ac.sub_classes.reduce((s, sc) => s + sc.funds.length, 0);
      html.push('<li>');
      html.push('<details class="border-l-2 border-primary-100 pl-2 hover:border-primary-300 transition">');
      html.push('<summary class="cursor-pointer select-none py-1 flex items-center gap-2">');
      html.push(`<span class="font-medium text-primary-900 px-1 rounded transition" data-tree-ac="${_esc(ac.name)}">${_esc(ac.name)}</span>`);
      html.push(`<span class="text-[11px] text-primary-500">(${total})</span>`);
      html.push('</summary>');
      html.push('<ul class="pl-3 mt-1 space-y-0.5">');
      for (const sc of ac.sub_classes) {
        html.push('<li>');
        html.push('<details class="border-l border-primary-100/60 pl-2">');
        html.push('<summary class="cursor-pointer select-none py-0.5 text-primary-700 flex items-center gap-2 text-[13px]">');
        html.push(`<span class="hover:text-primary-900 px-1 rounded transition" data-tree-sub="${_esc(ac.name)}::${_esc(sc.name)}">${_esc(sc.name)}</span>`);
        html.push(`<span class="text-[11px] text-primary-400">(${sc.funds.length})</span>`);
        html.push('</summary>');
        html.push('<ul class="pl-3 py-1 space-y-0.5">');
        for (const f of sc.funds) {
          html.push(`<li><button type="button" class="text-left text-[12px] text-primary-600 hover:text-primary-900 hover:underline w-full px-1 rounded transition" data-tree-fund="${_esc(f.id)}">${_esc(f.name)}</button></li>`);
        }
        html.push('</ul></details></li>');
      }
      html.push('</ul></details></li>');
    }
    html.push('</ul></details>');
    const wrapper = document.createElement('div');
    wrapper.innerHTML = html.join('');
    const card = wrapper.firstElementChild;
    anchor.parentNode.insertBefore(card, anchor);

    // Click handler: only fire when the LABEL span/button is clicked,
    // not when the disclosure triangle is clicked (that just expands).
    card.addEventListener('click', e => {
      const t = e.target.closest('[data-tree-fund], [data-tree-ac], [data-tree-sub]');
      if (!t) return;
      e.preventDefault();
      if (t.dataset.treeFund) { _selectFund(t.dataset.treeFund); _flash(t); }
      else if (t.dataset.treeSub) {
        const [ac, sub] = t.dataset.treeSub.split('::');
        _selectSubClass(ac, sub); _flash(t);
      }
      else if (t.dataset.treeAc) { _selectAssetClass(t.dataset.treeAc); _flash(t); }
    });
  }

  // Bypass the auth gate — the demo is read-only, no credentials needed.
  // We wait until app.js has finished defining boot(), then hide the gate and boot.
  function bypassAuthAndBoot() {
    const gate = document.getElementById('auth-gate');
    if (gate) gate.style.display = 'none';
    const modal = document.getElementById('login-modal');
    if (modal) modal.style.display = 'none';
    // Show a small "demo mode" banner so the user knows what they're looking at
    if (!document.getElementById('demo-banner')) {
      const b = document.createElement('div');
      b.id = 'demo-banner';
      b.textContent = 'Demo mode — data is anonymized and downloads are disabled.';
      b.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:9999;background:#1e40af;color:#fff;text-align:center;font-size:12px;padding:6px 12px;font-family:system-ui,-apple-system,sans-serif;font-weight:600';
      document.body.appendChild(b);
      document.body.style.paddingTop = '28px';
    }
    if (typeof boot === 'function') {
      try { boot(); } catch (e) { console.error('boot() failed:', e); }
      setTimeout(() => {
        try {
          // Initial seed: pre-set a date range (last ~9 months) so the page
          // lands on a populated Results panel, but doesn't constrain by
          // document type / fund / sponsor — leaving those filters free for
          // the user to set via NL or the structured panel.
          const today = new Date();
          const start = new Date(today); start.setMonth(start.getMonth() - 9);
          const fmt = d => d.toISOString().slice(0, 10);
          const s = document.getElementById('f-data-start');
          if (s) { s.value = fmt(start); s.dispatchEvent(new Event('change')); }
          if (typeof scheduleInstantSearch === 'function') scheduleInstantSearch(0);
          else if (typeof instantSearch === 'function') instantSearch();
          injectAssetTree();
        } catch (e) { console.error('initial search trigger failed:', e); }
      }, 600);

      // When the user clicks "Parse" (the NL submit button), wipe every other
      // filter first so each NL query starts from a clean slate, and add a
      // visible "parsing..." state on the button itself so the click is
      // unmistakable (was easy to think nothing happened).
      function attachNLReset() {
        const btn = document.getElementById('nl-parse');
        if (!btn) { setTimeout(attachNLReset, 200); return; }
        let originalText = btn.textContent;
        btn.addEventListener('click', () => {
          // 1. Wipe all other filters (clean-slate parse)
          const ids = ['f-asset-class','f-fund','f-doctype','f-entity','f-account',
                       'f-data-start','f-data-end','f-sponsor','f-status'];
          for (const id of ids) {
            const el = document.getElementById(id);
            if (!el) continue;
            if (el.tagName === 'SELECT') {
              [...el.options].forEach(o => o.selected = false);
              if (!el.multiple) el.selectedIndex = -1;
            } else {
              el.value = '';
            }
          }
          // 2. Visual feedback: turn the button blue and pulse
          btn.classList.remove('parsed-ok');
          btn.classList.add('parsing');
          btn.textContent = 'Parsing...';
          // After ~1.1s the parse + search has fired -> flash green for confirmation
          setTimeout(() => {
            btn.classList.remove('parsing');
            btn.classList.add('parsed-ok');
            btn.textContent = '✓ Parsed';
          }, 1100);
          // Then fade back to neutral
          setTimeout(() => {
            btn.classList.remove('parsed-ok');
            btn.textContent = originalText;
          }, 2400);
        }, true);  // capture phase so we run before the existing handler
      }
      attachNLReset();
    } else {
      // boot() not yet defined — try again in a tick
      setTimeout(bypassAuthAndBoot, 100);
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bypassAuthAndBoot);
  } else {
    bypassAuthAndBoot();
  }

  console.log('Canoe demo shim active.');
})();
