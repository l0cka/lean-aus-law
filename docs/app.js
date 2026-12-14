(() => {
  const PAGE_SIZE = 40;

  const KIND_META = {
    repealed_target_act: { label: "Repealed Act / Sunsetted LI", pill: "pill-alarm" },
    dangling_external_ref: { label: "Missing External Provision", pill: "pill-alarm" },
    repealed_target_provision: { label: "Repealed External Provision", pill: "pill-caution" },
    repealed_internal_ref: { label: "Repealed Internal Provision", pill: "pill-caution" },
    phantom_imported_definition: { label: "Phantom Imported Definition", pill: "pill-alarm" },
    numeric_boundary_gap: { label: "Strict Numeric Boundary Gap", pill: "pill-caution" },
    outdated_short_title_ref: { label: "Superseded Short Title", pill: "pill-caution" },
    unincorporated_commenced_amendments: { label: "Unincorporated Amendments", pill: "pill-amended" },
    duplicate_definition_in_scope: { label: "Duplicate Definition in Scope", pill: "pill-trust" },
    opc_misdescribed_amendment_unincorporated: { label: "OPC (md not incorp)", pill: "pill-alarm" },
    opc_misdescribed_amendment: { label: "OPC (md) Editorial Patch", pill: "pill-caution" },
    missing_dictionary_term: { label: "Missing Dictionary Term", pill: "pill-amended" },
    dangling_internal_ref: { label: "Dangling Internal Ref (AST)", pill: "pill-neutral" },
    duplicate_sibling_number: { label: "Duplicate Sibling Number", pill: "pill-neutral" },
    means: { label: "means (replaces)", pill: "pill-alarm" },
    includes: { label: "includes (adds)", pill: "pill-trust" },
    excludes: { label: "does not include", pill: "pill-caution" },
    import: { label: "imported meaning", pill: "pill-amended" },
    signpost: { label: "signpost", pill: "pill-neutral" },
    other: { label: "other (replaces)", pill: "pill-neutral" }
  };

  const SCOPE_META = [
    { key: "ch", label: "Chapter", short: "Ch" },
    { key: "pt", label: "Part", short: "Pt" },
    { key: "div", label: "Division", short: "Div" },
    { key: "sdiv", label: "Subdivision", short: "Subdiv" },
    { key: "s", label: "Section", short: "Sec" },
    { key: "cl", label: "Clause", short: "Cl" }
  ];

  const ERAS = [
    { id: "1900-1949", label: "1901–1949", min: 1900, max: 1949 },
    { id: "1950-1989", label: "1950–1989", min: 1950, max: 1989 },
    { id: "1990-2009", label: "1990–2009", min: 1990, max: 2009 },
    { id: "2010-2026", label: "2010–2026", min: 2010, max: 2026 }
  ];

  const TABS = [
    {
      id: "tier1",
      label: "Live Faults",
      note: "<strong>Tier 1 High-Precision Cross-Reference Faults (~94–97% blind-audit verified):</strong> Operative provisions citing repealed Acts/instruments or missing/repealed sections. Every row carries a zero-axiom Lean 4 theorem in <code>AusLaw.Proofs.*</code>.",
      warn: false
    },
    {
      id: "logic",
      label: "Logic Proofs",
      note: "<strong>Tier 1B Formal Logic &amp; Definition-Graph Proofs (100% hand-audited):</strong> 19 zero-occurrence <code>phantom_imported_definition</code> theorems plus 2 benign strict numeric boundary gaps. 0 circular definitions and 0 unsatisfiable numeric windows across 1.55M provisions.",
      warn: false
    },
    {
      id: "mechanical",
      label: "OPC & Register",
      note: "<strong>Tier 2 Official Federal Register &amp; OPC Endnote 4 Findings:</strong> Superseded short titles, commenced amendments awaiting compilation on 2026-12-09, duplicate definitions in one scope, and official Parliamentary drafting misfires (<code>(md not incorp)</code> and <code>(md)</code>).",
      warn: false
    },
    {
      id: "hazards",
      label: "Binding Hazards",
      note: "<strong>Scoped Definition Binding Hazards (not faults · 80% real on Round 4 source audit):</strong> Outer definitions referencing a term redefined inside a Part, Division, or section. <code>Binding.lean</code> and <code>KernelBridge.lean</code> prove with zero axioms that these are the only sites where lexical vs read-in binding can diverge.",
      warn: false
    },
    {
      id: "tier3",
      label: "Broad AST",
      note: "<strong>Tier 3 Precision Caveat:</strong> Every row is proved against the extracted AST in Lean 4, but non-OPC agency Word templates, technical standards, and munitions lists mix structural formatting noise with genuine internal cross-reference typos.",
      warn: true
    }
  ];

  const QUEUE_KEY = "lean-aus-law-review-queue-v1";
  const ISSUE_BASE = "https://github.com/l0cka/lean-aus-law/issues/new";

  const FAULT_VERDICT_OPTS = [
    ["confirmed_fault", "Confirmed fault (verified on Register)"],
    ["false_positive", "False positive (parser / extraction noise)"],
    ["benign_contextual", "Contextual / legally harmless"],
    ["unsure", "Unsure / needs deeper check"]
  ];

  const HAZARD_VERDICT_OPTS = [
    ["real_lexical", "Real hazard — lexical reading right"],
    ["real_read_in", "Real hazard — read-in reading right"],
    ["real_nothing_turns", "Real hazard — nothing turns on it"],
    ["not_real", "Not real (false positive)"],
    ["unsure", "Unsure / needs full-text check"]
  ];

  const FAULT_FP_OPTS = [
    ["none", "None / not applicable"],
    ["non_opc_formatting", "Non-OPC agency formatting / standard"],
    ["heading_or_note_match", "Matched inside heading or note"],
    ["wrong_target_resolution", "Resolved to wrong target Act or section"],
    ["amendment_already_in_force", "Amendment already superseded / in force"],
    ["transitional_misclassified", "Transitional / historical clause misclassified"],
    ["other", "Other parser or metadata artefact"]
  ];

  const HAZARD_FP_OPTS = [
    ["none", "None / not applicable"],
    ["ordinary_sense", "Word used in ordinary or different sense"],
    ["longer_term_substring", "Matched inside a longer compound term"],
    ["wrong_scope_limit", "Local definition limited to different context"],
    ["anaphoric_shorthand", "Anaphoric shorthand reference"],
    ["heading_match", "Matched inside a heading"],
    ["other", "Other false positive"]
  ];

  const state = {
    summary: null,
    community: { records: {}, generated_from: {}, disclaimer: "" },
    queue: {},
    cache: {},
    tab: "tier1",
    query: "",
    kind: "all",
    scopeKind: "all",
    inst: "all",
    era: "all",
    decade: null,
    reviewStatus: "all",
    includeTransitional: false,
    selectedSid: "",
    selectedTarget: "",
    viewMode: "table",
    showAtlas: true,
    sortKey: "act",
    sortDir: 1,
    page: 1,
    expandedId: null,
    filtered: []
  };

  const fmt = (n) => Number(n || 0).toLocaleString("en-AU");

  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  function trunc(text, max) {
    const clean = String(text || "").trim();
    return clean.length > max ? clean.slice(0, max - 1).trimEnd() + "…" : clean;
  }

  function highlight(text, needle) {
    const safe = esc(text || "");
    if (!needle || needle.length < 2) return safe;
    const escapedNeedle = esc(needle).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    try {
      return safe.replace(new RegExp(`(${escapedNeedle})`, "gi"), '<mark class="hl">$1</mark>');
    } catch {
      return safe;
    }
  }

  async function fetchJson(name) {
    if (state.cache[name]) return state.cache[name];
    const resp = await fetch(`data/${name}`);
    if (!resp.ok) throw new Error(`HTTP ${resp.status} loading data/${name}`);
    const data = await resp.json();
    state.cache[name] = data;
    return data;
  }

  function initTheme() {
    const btn = document.getElementById("theme-toggle");
    const current = () => {
      const explicit = document.documentElement.dataset.theme;
      if (explicit === "dark" || explicit === "light") return explicit;
      return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    };
    const updateLabel = () => {
      btn.textContent = current() === "dark" ? "Light" : "Dark";
    };
    updateLabel();
    btn.addEventListener("click", () => {
      const next = current() === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      try {
        localStorage.setItem("lean-aus-law-theme", next);
      } catch {}
      updateLabel();
    });
  }

  function parseHash() {
    const raw = (window.location.hash || "").replace(/^#/, "");
    if (!raw) return;
    const [tabPart, queryPart] = raw.split("?");
    if (TABS.some((t) => t.id === tabPart)) state.tab = tabPart;
    const p = new URLSearchParams(queryPart || "");
    state.query = p.get("q") || "";
    state.kind = p.get("kind") || "all";
    state.scopeKind = p.get("sk") || "all";
    state.inst = p.get("inst") || "all";
    state.era = p.get("era") || "all";
    state.decade = p.get("dec") ? Number(p.get("dec")) : null;
    state.selectedSid = p.get("sid") || "";
    state.selectedTarget = p.get("tgt") || "";
    state.reviewStatus = p.get("rev") || "all";
    state.includeTransitional = p.get("tr") === "1";
  }

  function syncHash() {
    const p = new URLSearchParams();
    if (state.query) p.set("q", state.query);
    if (state.kind !== "all") p.set("kind", state.kind);
    if (state.scopeKind !== "all") p.set("sk", state.scopeKind);
    if (state.inst !== "all") p.set("inst", state.inst);
    if (state.era !== "all") p.set("era", state.era);
    if (state.decade != null) p.set("dec", String(state.decade));
    if (state.selectedSid) p.set("sid", state.selectedSid);
    if (state.selectedTarget) p.set("tgt", state.selectedTarget);
    if (state.reviewStatus !== "all") p.set("rev", state.reviewStatus);
    if (state.includeTransitional && (state.tab === "tier1" || state.tab === "tier3" || state.tab === "hazards")) {
      p.set("tr", "1");
    }
    const qs = p.toString();
    const next = `#${state.tab}${qs ? "?" + qs : ""}`;
    if (window.location.hash !== next) history.replaceState(null, "", next);
  }

  function rowKind(r) {
    return state.tab === "hazards" ? r.cq : r.k;
  }

  function rowMatchesQuery(r, qLower) {
    if (!qLower) return true;
    const hay =
      state.tab === "hazards"
        ? `${r.act} ${r.sid} ${r.cid} ${r.sc} ${r.it} ${r.ct} ${r.cq} ${r.icit} ${r.ccit} ${r.ucit} ${r.itxt} ${r.ctxt} ${r.utxt} ${r.thm}`
        : `${r.act} ${r.sid} ${r.cid} ${r.cit} ${r.k} ${r.raw} ${r.txt} ${r.tact} ${r.tpath} ${r.ev} ${r.thm}`;
    return hay.toLowerCase().includes(qLower);
  }

  function rowMatchesEra(r) {
    if (state.decade != null) {
      return Math.floor((r.yr || 2000) / 10) * 10 === state.decade;
    }
    if (state.era === "all") return true;
    const spec = ERAS.find((e) => e.id === state.era);
    if (!spec) return true;
    const y = r.yr || 2000;
    return y >= spec.min && y <= spec.max;
  }

  function renderHeaderStats() {
    const s = state.summary;
    const ex = s.explorer;
    document.getElementById("lead-copy").textContent =
      `Independent verification of ${fmt(s.corpus.in_force_compilations_parsed)} in-force Commonwealth Acts and legislative instruments (${fmt(s.corpus.active_provisions)} provisions · ${fmt(s.corpus.definitions_extracted)} definitions · ${fmt(s.corpus.resolved_citations_checked)} citations). Every proof compiles in Lean 4 with zero axioms.`;
    document.getElementById("stamp-theorems").textContent =
      `${fmt(s.verification.zero_axiom_theorems_total)} theorems verified by rfl`;

    const cells = [
      { num: fmt(s.corpus.in_force_compilations_parsed), name: "in-force laws", note: "99.94% of Register", cls: "", tab: "tier1" },
      { num: fmt(ex.tier1_operative_total), name: "live cross-ref faults", note: "670 Acts · 616 LIs (~95%)", cls: "alarm", tab: "tier1" },
      { num: `${fmt(s.by_kind.proved.phantom_imported_definition)} / 19`, name: "phantom definitions", note: "100% audited · 0 cycles", cls: "alarm", tab: "logic" },
      { num: fmt(ex.tier2_mechanical_total), name: "OPC & register faults", note: "65 (md not incorp) · 654 titles", cls: "caution", tab: "mechanical" },
      { num: fmt(ex.hazards_total), name: "binding hazards", note: `${fmt(s.hazards.instruments_affected)} laws · 80% real (Round 4)`, cls: "", tab: "hazards" }
    ];

    const strip = document.getElementById("stat-strip");
    strip.innerHTML = cells
      .map(
        (c) => `
        <button type="button" class="stat-cell" data-jump="${c.tab}">
          <span class="stat-top"><span class="stat-num ${c.cls}">${esc(c.num)}</span><span class="stat-name">${esc(c.name)}</span></span>
          <span class="stat-note">${esc(c.note)}</span>
        </button>`
      )
      .join("");
    strip.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jump));
    });
  }

  function renderTabs() {
    const ex = state.summary.explorer;
    const counts = {
      tier1: ex.tier1_operative_total,
      logic: ex.tier1b_logic_total,
      mechanical: ex.tier2_mechanical_total,
      hazards: ex.hazards_total,
      tier3: ex.tier3_total
    };
    const nav = document.getElementById("nav-tabs");
    nav.innerHTML = TABS.map(
      (t) => `
      <button type="button" role="tab" aria-selected="${state.tab === t.id}" class="nav-tab ${state.tab === t.id ? "active" : ""}" data-tab="${t.id}">
        <span>${esc(t.label)}</span>
        <span class="nav-tab-count">${fmt(counts[t.id])}</span>
      </button>`
    ).join("");
    nav.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    const active = TABS.find((t) => t.id === state.tab);
    const note = document.getElementById("context-note");
    note.className = `context-note${active.warn ? " warn" : ""}`;
    note.innerHTML = active.note;
  }

  async function getActiveDataset() {
    if (state.tab === "tier1") {
      const base = (await fetchJson("tier1.json")).filter((r) => r.f === "cross_reference");
      if (!state.includeTransitional) return base;
      const tr = await fetchJson("tier1_transitional.json");
      return base.concat(tr);
    }
    if (state.tab === "logic") {
      return (await fetchJson("tier1.json")).filter((r) => r.f === "logic");
    }
    if (state.tab === "mechanical") {
      return await fetchJson("mechanical.json");
    }
    if (state.tab === "hazards") {
      const all = await fetchJson("hazards.json");
      return state.includeTransitional ? all : all.filter((r) => r.ctx === "operative");
    }
    if (state.tab === "tier3") {
      const all = await fetchJson("tier3.json");
      return state.includeTransitional ? all : all.filter((r) => r.ctx === "operative");
    }
    return [];
  }

  function datasetForTab(tab) {
    if (tab === "hazards") return "hazards";
    if (tab === "mechanical") return "mechanical";
    return "proved";
  }

  function communityRecord(id) {
    return (state.community && state.community.records && state.community.records[id]) || null;
  }

  function loadQueue() {
    try {
      const raw = localStorage.getItem(QUEUE_KEY);
      const parsed = raw ? JSON.parse(raw) : {};
      state.queue = parsed && typeof parsed === "object" ? parsed : {};
    } catch {
      state.queue = {};
    }
  }

  function saveQueue() {
    try {
      localStorage.setItem(QUEUE_KEY, JSON.stringify(state.queue));
    } catch {}
  }

  function rowMatchesReviewStatus(r) {
    if (state.reviewStatus === "all") return true;
    const c = communityRecord(r.id);
    const q = Boolean(state.queue[r.id]);
    if (state.reviewStatus === "needs_review") return !c || (c.n === 0 && !c.m);
    if (state.reviewStatus === "has_community") return Boolean(c && c.n > 0);
    if (state.reviewStatus === "disputed") return Boolean(c && c.disputed);
    if (state.reviewStatus === "maintainer") return Boolean(c && c.m);
    if (state.reviewStatus === "queued") return q;
    return true;
  }

  function filterRows(baseRows, omit = {}) {
    const qLower = state.query.trim().toLowerCase();
    return baseRows.filter((r) => {
      if (!omit.inst) {
        if (state.inst === "act" && r.li) return false;
        if (state.inst === "li" && !r.li) return false;
      }
      if (!omit.kind && state.kind !== "all" && rowKind(r) !== state.kind) return false;
      if (!omit.scopeKind && state.tab === "hazards" && state.scopeKind !== "all" && r.sk !== state.scopeKind) {
        return false;
      }
      if (!omit.era && !rowMatchesEra(r)) return false;
      if (!omit.review && !rowMatchesReviewStatus(r)) return false;
      if (!omit.sid && state.selectedSid && r.sid !== state.selectedSid) return false;
      if (!omit.target && state.selectedTarget && r.tact !== state.selectedTarget) return false;
      return rowMatchesQuery(r, qLower);
    });
  }

  function renderSidebarFacets(baseRows) {
    const chips = [];
    if (state.selectedSid) chips.push({ k: "sid", text: `Law: ${state.selectedSid}` });
    if (state.selectedTarget) chips.push({ k: "target", text: `Target: ${trunc(state.selectedTarget, 24)}` });
    if (state.kind !== "all") chips.push({ k: "kind", text: (KIND_META[state.kind] || { label: state.kind }).label });
    if (state.scopeKind !== "all") {
      const sm = SCOPE_META.find((s) => s.key === state.scopeKind);
      chips.push({ k: "sk", text: `Scope: ${sm ? sm.label : state.scopeKind}` });
    }
    if (state.inst !== "all") chips.push({ k: "inst", text: state.inst === "act" ? "Principal Acts" : "Instruments" });
    if (state.decade != null) chips.push({ k: "decade", text: `Decade: ${state.decade}s` });
    else if (state.era !== "all") chips.push({ k: "era", text: `Era: ${state.era}` });
    if (state.reviewStatus !== "all") chips.push({ k: "review", text: `Review: ${state.reviewStatus.replace(/_/g, " ")}` });
    if (state.query.trim()) chips.push({ k: "query", text: `"${trunc(state.query.trim(), 20)}"` });

    const chipBox = document.getElementById("active-chips");
    chipBox.innerHTML = chips
      .map((c) => `<button type="button" class="chip" data-clear="${c.k}">${esc(c.text)} &times;</button>`)
      .join("");
    chipBox.querySelectorAll("[data-clear]").forEach((b) => {
      b.addEventListener("click", () => {
        const w = b.dataset.clear;
        if (w === "sid") state.selectedSid = "";
        if (w === "target") state.selectedTarget = "";
        if (w === "kind") state.kind = "all";
        if (w === "sk") state.scopeKind = "all";
        if (w === "inst") state.inst = "all";
        if (w === "decade") state.decade = null;
        if (w === "era") state.era = "all";
        if (w === "review") state.reviewStatus = "all";
        if (w === "query") {
          state.query = "";
          document.getElementById("search-input").value = "";
          document.getElementById("search-clear").classList.remove("visible");
        }
        state.page = 1;
        refreshView();
      });
    });

    const badge = document.getElementById("mobile-filter-badge");
    badge.textContent = chips.length ? `${chips.length} active` : "Show";

    document.getElementById("facet-kind-title").textContent =
      state.tab === "hazards" ? "Local Redefinition Form" : "Defect Kind";
    const kindPool = filterRows(baseRows, { kind: true });
    const kCounts = new Map();
    for (const r of kindPool) kCounts.set(rowKind(r), (kCounts.get(rowKind(r)) || 0) + 1);
    const kindRows = [["all", kindPool.length], ...[...kCounts.entries()].sort((a, b) => b[1] - a[1])];
    const fk = document.getElementById("facet-kinds");
    fk.innerHTML = kindRows
      .map(([k, cnt]) => {
        const lbl = k === "all" ? "All kinds" : (KIND_META[k] || { label: k }).label;
        return `
          <label class="facet-option">
            <span class="facet-left"><input type="radio" name="facet-kind" value="${esc(k)}" ${state.kind === k ? "checked" : ""} /><span class="facet-label">${esc(lbl)}</span></span>
            <span class="facet-cnt">${fmt(cnt)}</span>
          </label>`;
      })
      .join("");
    fk.querySelectorAll("input").forEach((inp) => {
      inp.addEventListener("change", () => {
        state.kind = inp.value;
        state.page = 1;
        state.expandedId = null;
        refreshView();
      });
    });

    const scopeGroup = document.getElementById("facet-scope-group");
    if (state.tab === "hazards") {
      scopeGroup.style.display = "block";
      const sPool = filterRows(baseRows, { scopeKind: true });
      const sCounts = new Map();
      for (const r of sPool) sCounts.set(r.sk, (sCounts.get(r.sk) || 0) + 1);
      const fs = document.getElementById("facet-scopes");
      const opts = [{ key: "all", label: "All scopes", cnt: sPool.length }].concat(
        SCOPE_META.filter((m) => sCounts.get(m.key)).map((m) => ({
          key: m.key,
          label: m.label,
          cnt: sCounts.get(m.key)
        }))
      );
      fs.innerHTML = opts
        .map(
          (o) => `
          <label class="facet-option">
            <span class="facet-left"><input type="radio" name="facet-scope" value="${esc(o.key)}" ${state.scopeKind === o.key ? "checked" : ""} /><span class="facet-label">${esc(o.label)}</span></span>
            <span class="facet-cnt">${fmt(o.cnt)}</span>
          </label>`
        )
        .join("");
      fs.querySelectorAll("input").forEach((inp) => {
        inp.addEventListener("change", () => {
          state.scopeKind = inp.value;
          state.page = 1;
          refreshView();
        });
      });
    } else {
      scopeGroup.style.display = "none";
    }

    const instPool = filterRows(baseRows, { inst: true });
    let actCnt = 0;
    let liCnt = 0;
    for (const r of instPool) {
      if (r.li) liCnt += 1;
      else actCnt += 1;
    }
    const fi = document.getElementById("facet-inst");
    fi.innerHTML = [
      ["all", "All instruments", instPool.length],
      ["act", "Principal Acts", actCnt],
      ["li", "Legislative Instruments", liCnt]
    ]
      .map(
        ([v, lbl, cnt]) => `
        <label class="facet-option">
          <span class="facet-left"><input type="radio" name="facet-inst" value="${v}" ${state.inst === v ? "checked" : ""} /><span class="facet-label">${lbl}</span></span>
          <span class="facet-cnt">${fmt(cnt)}</span>
        </label>`
      )
      .join("");
    fi.querySelectorAll("input").forEach((inp) => {
      inp.addEventListener("change", () => {
        state.inst = inp.value;
        state.page = 1;
        refreshView();
      });
    });

    const ctxGroup = document.getElementById("facet-context-group");
    if (state.tab === "tier1" || state.tab === "hazards" || state.tab === "tier3") {
      ctxGroup.style.display = "block";
      const fc = document.getElementById("facet-context");
      fc.innerHTML = `
        <label class="facet-option">
          <span class="facet-left"><input type="checkbox" id="sidebar-tr-toggle" ${state.includeTransitional ? "checked" : ""} /><span class="facet-label">Include transitional</span></span>
        </label>`;
      document.getElementById("sidebar-tr-toggle").addEventListener("change", (ev) => {
        state.includeTransitional = ev.target.checked;
        state.page = 1;
        state.expandedId = null;
        refreshView();
      });
    } else {
      ctxGroup.style.display = "none";
    }

    const eraPool = filterRows(baseRows, { era: true });
    const fe = document.getElementById("facet-eras");
    const eraItems = [{ id: "all", label: "All eras (1901–2026)", cnt: eraPool.length }].concat(
      ERAS.map((e) => ({
        id: e.id,
        label: e.label,
        cnt: eraPool.filter((r) => (r.yr || 2000) >= e.min && (r.yr || 2000) <= e.max).length
      }))
    );
    fe.innerHTML = eraItems
      .map(
        (e) => `
        <label class="facet-option">
          <span class="facet-left"><input type="radio" name="facet-era" value="${e.id}" ${state.decade == null && state.era === e.id ? "checked" : ""} /><span class="facet-label">${e.label}</span></span>
          <span class="facet-cnt">${fmt(e.cnt)}</span>
        </label>`
      )
      .join("");
    fe.querySelectorAll("input").forEach((inp) => {
      inp.addEventListener("change", () => {
        state.decade = null;
        state.era = inp.value;
        state.page = 1;
        refreshView();
      });
    });

    const revPool = filterRows(baseRows, { review: true });
    let revNeeds = 0;
    let revHas = 0;
    let revDisp = 0;
    let revMaint = 0;
    let revQueued = 0;
    for (const r of revPool) {
      const c = communityRecord(r.id);
      if (!c || (c.n === 0 && !c.m)) revNeeds += 1;
      if (c && c.n > 0) revHas += 1;
      if (c && c.disputed) revDisp += 1;
      if (c && c.m) revMaint += 1;
      if (state.queue[r.id]) revQueued += 1;
    }
    const fr = document.getElementById("facet-review");
    const revOpts = [
      ["all", "All records", revPool.length],
      ["needs_review", "Needs review", revNeeds],
      ["has_community", "Has community input", revHas],
      ["disputed", "Disputed signals", revDisp],
      ["maintainer", "Maintainer audited", revMaint],
      ["queued", "In my queue", revQueued]
    ];
    fr.innerHTML = revOpts
      .map(
        ([v, lbl, cnt]) => `
        <label class="facet-option">
          <span class="facet-left"><input type="radio" name="facet-review" value="${v}" ${state.reviewStatus === v ? "checked" : ""} /><span class="facet-label">${lbl}</span></span>
          <span class="facet-cnt">${fmt(cnt)}</span>
        </label>`
      )
      .join("");
    fr.querySelectorAll("input").forEach((inp) => {
      inp.addEventListener("change", () => {
        state.reviewStatus = inp.value;
        state.page = 1;
        refreshView();
      });
    });
  }

  function renderEraHistogram(baseRows) {
    const rows = filterRows(baseRows, { era: true });
    const decades = [];
    for (let d = 1900; d <= 2020; d += 10) decades.push(d);
    const byDec = new Map(decades.map((d) => [d, { act: 0, li: 0 }]));
    for (const r of rows) {
      const dec = Math.max(1900, Math.min(2020, Math.floor((r.yr || 2000) / 10) * 10));
      const b = byDec.get(dec);
      if (r.li) b.li += 1;
      else b.act += 1;
    }

    const maxTot = Math.max(1, ...decades.map((d) => byDec.get(d).act + byDec.get(d).li));
    const W = 520;
    const H = 196;
    const padL = 34;
    const padR = 10;
    const padT = 18;
    const padB = 28;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const step = plotW / decades.length;
    const barW = Math.max(14, step - 9);

    const gridLines = [0, 0.5, 1].map((frac) => {
      const y = padT + plotH * (1 - frac);
      const val = Math.round(maxTot * frac);
      return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--rule-hair)" stroke-width="1" />
              <text x="${padL - 6}" y="${y + 3}" text-anchor="end" class="svg-axis-label">${val}</text>`;
    });

    const bars = decades
      .map((dec, idx) => {
        const b = byDec.get(dec);
        const tot = b.act + b.li;
        const x = padL + idx * step + (step - barW) / 2;
        const hAct = (b.act / maxTot) * plotH;
        const hLi = (b.li / maxTot) * plotH;
        const yAct = padT + plotH - hAct;
        const yLi = yAct - hLi;
        const selected = state.decade === dec;
        const dimmed = state.decade != null && !selected;
        const opacity = dimmed ? "0.32" : "1";
        const shortDec = String(dec).slice(2) + "s";
        return `
          <g class="svg-clickable" data-dec="${dec}" opacity="${opacity}">
            <title>${dec}s: ${tot} total (${b.act} Acts, ${b.li} Legislative Instruments) — click to filter</title>
            <rect x="${x - 3}" y="${padT}" width="${barW + 6}" height="${plotH}" fill="transparent" />
            ${hAct > 0 ? `<rect x="${x}" y="${yAct}" width="${barW}" height="${hAct}" rx="2" fill="${selected ? "var(--chart-accent)" : "var(--chart-act)"}" />` : ""}
            ${hLi > 0 ? `<rect x="${x}" y="${yLi}" width="${barW}" height="${hLi}" rx="2" fill="${selected ? "var(--chart-accent)" : "var(--chart-li)"}" />` : ""}
            ${tot > 0 ? `<text x="${x + barW / 2}" y="${Math.max(11, yLi - 4)}" text-anchor="middle" class="svg-axis-label">${tot}</text>` : ""}
            <text x="${x + barW / 2}" y="${H - 9}" text-anchor="middle" class="svg-axis-label" font-weight="${selected ? "700" : "400"}">${shortDec}</text>
          </g>`;
      })
      .join("");

    const host = document.getElementById("left-chart-host");
    host.innerHTML = `<svg class="svg-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Enactment decade histogram">${gridLines.join("")}${bars}</svg>`;
    host.querySelectorAll("[data-dec]").forEach((g) => {
      g.addEventListener("click", () => {
        const d = Number(g.dataset.dec);
        state.decade = state.decade === d ? null : d;
        state.era = "all";
        state.page = 1;
        refreshView();
      });
    });

    document.getElementById("left-chart-caption").textContent =
      state.tab === "hazards"
        ? "Binding hazards cluster in 1901–1918 and 1990s–2000s statutes and drop sharply after OPC's modern single-Dictionary drafting policy."
        : "Original enactment decade extracted from statute titles (avoiding 2004 backcapture ID artefacts). Click any bar to isolate a decade.";
  }

  function renderCitationFlow(baseRows) {
    const rows = filterRows(baseRows, { sid: true, target: true }).filter((r) => r.tact && r.tact !== r.act);
    document.getElementById("right-chart-title").textContent = "Ghost Statutes & Broken Citation Flow";
    document.getElementById("right-chart-sub").textContent =
      "Top source laws (left) citing missing or repealed target statutes (right). Click any node to filter.";
    document.getElementById("right-chart-legend").innerHTML =
      `<span><i class="legend-swatch" style="background:var(--chart-act)"></i>Source</span><span><i class="legend-swatch" style="background:var(--chart-accent)"></i>Target</span>`;

    const host = document.getElementById("right-chart-host");
    if (!rows.length) {
      host.innerHTML = `<div class="empty-cell" style="padding:24px;">No cross-statute citation flows in the current filter slice.</div>`;
      document.getElementById("right-chart-caption").textContent = "";
      return;
    }

    const srcMap = new Map();
    const srcTitle = new Map();
    const tgtMap = new Map();
    const edgeMap = new Map();
    for (const r of rows) {
      srcMap.set(r.sid, (srcMap.get(r.sid) || 0) + 1);
      srcTitle.set(r.sid, r.act);
      tgtMap.set(r.tact, (tgtMap.get(r.tact) || 0) + 1);
      const ek = `${r.sid}|||${r.tact}`;
      edgeMap.set(ek, (edgeMap.get(ek) || 0) + 1);
    }

    const topSrc = [...srcMap.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6);
    const topTgt = [...tgtMap.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6);
    const srcSet = new Set(topSrc.map(([k]) => k));
    const tgtSet = new Set(topTgt.map(([k]) => k));

    const W = 520;
    const H = 196;
    const leftX = 186;
    const rightX = 334;
    const rowH = 26;
    const topY = 14;

    const srcY = new Map();
    topSrc.forEach(([sid], i) => srcY.set(sid, topY + i * rowH + 10));
    const tgtY = new Map();
    topTgt.forEach(([tact], i) => tgtY.set(tact, topY + i * rowH + 10));

    const ribbons = [];
    for (const [ek, cnt] of edgeMap.entries()) {
      const [sid, tact] = ek.split("|||");
      if (!srcSet.has(sid) || !tgtSet.has(tact)) continue;
      const y1 = srcY.get(sid);
      const y2 = tgtY.get(tact);
      const active = state.selectedSid === sid || state.selectedTarget === tact;
      const sw = Math.max(1.5, Math.min(11, cnt * 0.45));
      ribbons.push(
        `<path d="M ${leftX + 8} ${y1} C ${leftX + 68} ${y1}, ${rightX - 68} ${y2}, ${rightX - 8} ${y2}" fill="none" stroke="${active ? "var(--chart-ribbon-active)" : "var(--chart-ribbon)"}" stroke-width="${sw}"><title>${esc(srcTitle.get(sid))} → ${esc(tact)} (${cnt})</title></path>`
      );
    }

    const leftNodes = topSrc
      .map(([sid, cnt]) => {
        const y = srcY.get(sid);
        const sel = state.selectedSid === sid;
        return `
          <g class="svg-clickable" data-flow-sid="${esc(sid)}">
            <title>${esc(srcTitle.get(sid))} (${cnt} broken external refs)</title>
            <rect x="${leftX}" y="${y - 8}" width="8" height="16" rx="2" fill="${sel ? "var(--chart-accent)" : "var(--chart-act)"}" />
            <text x="${leftX - 6}" y="${y + 4}" text-anchor="end" class="svg-node-label" font-weight="${sel ? "700" : "400"}">${esc(trunc(srcTitle.get(sid), 25))} (${cnt})</text>
          </g>`;
      })
      .join("");

    const rightNodes = topTgt
      .map(([tact, cnt]) => {
        const y = tgtY.get(tact);
        const sel = state.selectedTarget === tact;
        return `
          <g class="svg-clickable" data-flow-tgt="${esc(tact)}">
            <title>${esc(tact)} (${cnt} incoming broken refs)</title>
            <rect x="${rightX - 8}" y="${y - 8}" width="8" height="16" rx="2" fill="${sel ? "var(--chart-act)" : "var(--chart-accent)"}" />
            <text x="${rightX + 6}" y="${y + 4}" text-anchor="start" class="svg-node-label" font-weight="${sel ? "700" : "400"}">${esc(trunc(tact, 25))} (${cnt})</text>
          </g>`;
      })
      .join("");

    host.innerHTML = `<svg class="svg-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Broken cross-statute citation flow">${ribbons.join("")}${leftNodes}${rightNodes}</svg>`;
    host.querySelectorAll("[data-flow-sid]").forEach((g) => {
      g.addEventListener("click", () => {
        const sid = g.dataset.flowSid;
        state.selectedSid = state.selectedSid === sid ? "" : sid;
        state.page = 1;
        refreshView();
      });
    });
    host.querySelectorAll("[data-flow-tgt]").forEach((g) => {
      g.addEventListener("click", () => {
        const tgt = g.dataset.flowTgt;
        state.selectedTarget = state.selectedTarget === tgt ? "" : tgt;
        state.page = 1;
        refreshView();
      });
    });

    document.getElementById("right-chart-caption").textContent =
      `Showing top 6 citing laws and top 6 referenced targets across ${fmt(rows.length)} cross-statute defects.`;
  }

  function renderScopeAnatomy(baseRows) {
    const rows = filterRows(baseRows, { scopeKind: true });
    document.getElementById("right-chart-title").textContent = "Nested Statutory Scope Anatomy";
    document.getElementById("right-chart-sub").textContent =
      "Where local redefinitions override outer definitions. Click any nested scope level to filter.";
    document.getElementById("right-chart-legend").innerHTML = "";

    const counts = new Map();
    for (const r of rows) counts.set(r.sk, (counts.get(r.sk) || 0) + 1);
    const total = Math.max(1, rows.length);

    const levels = [
      { key: "ch", label: "Chapter", x: 14, y: 12, w: 492, h: 174 },
      { key: "pt", label: "Part", x: 32, y: 40, w: 456, h: 138 },
      { key: "div", label: "Division", x: 50, y: 68, w: 420, h: 102 },
      { key: "sdiv", label: "Subdivision", x: 68, y: 96, w: 384, h: 66 },
      { key: "s", label: "Section", x: 86, y: 124, w: 348, h: 30 }
    ];

    const boxes = levels
      .map((lv) => {
        const cnt = counts.get(lv.key) || 0;
        const pct = Math.round((cnt / total) * 100);
        const sel = state.scopeKind === lv.key;
        const fill = sel ? "var(--primary-tint)" : "var(--background)";
        const stroke = sel ? "var(--chart-accent)" : "var(--primary)";
        const sw = sel ? 2.2 : 1.1;
        const barMax = 104;
        const barW = Math.max(0, Math.round((cnt / total) * barMax));
        const barX = lv.x + lv.w - 208;
        return `
          <g class="svg-clickable" data-anatomy-sk="${lv.key}">
            <title>${lv.label}: ${cnt} hazards (${pct}%) — click to filter</title>
            <rect x="${lv.x}" y="${lv.y}" width="${lv.w}" height="${lv.h}" rx="4" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" />
            <text x="${lv.x + 10}" y="${lv.y + 19}" class="svg-node-label" font-weight="700">${lv.label}</text>
            <rect x="${barX}" y="${lv.y + 10}" width="${barMax}" height="9" rx="2" fill="var(--muted)" />
            <rect x="${barX}" y="${lv.y + 10}" width="${barW}" height="9" rx="2" fill="${sel ? "var(--chart-accent)" : "var(--chart-act)"}" />
            <text x="${lv.x + lv.w - 10}" y="${lv.y + 19}" text-anchor="end" class="svg-num-label">${fmt(cnt)} (${pct}%)</text>
          </g>`;
      })
      .join("");

    const host = document.getElementById("right-chart-host");
    host.innerHTML = `<svg class="svg-chart" viewBox="0 0 520 196" role="img" aria-label="Nested statutory scope anatomy">${boxes}</svg>`;
    host.querySelectorAll("[data-anatomy-sk]").forEach((g) => {
      g.addEventListener("click", () => {
        const k = g.dataset.anatomySk;
        state.scopeKind = state.scopeKind === k ? "all" : k;
        state.page = 1;
        refreshView();
      });
    });

    document.getElementById("right-chart-caption").textContent =
      "Every nested level inherits definitions from its ancestors unless blocked by a local means/replacing clause (Theorem 22: isBindingHazard_sound).";
  }

  function renderTopLawsChart(baseRows) {
    const rows = filterRows(baseRows, { sid: true });
    document.getElementById("right-chart-title").textContent = "Most Affected Statutes";
    document.getElementById("right-chart-sub").textContent =
      "Top 6 statutes in the current filtered view. Click any bar to isolate that law.";
    document.getElementById("right-chart-legend").innerHTML = "";

    const counts = new Map();
    const titles = new Map();
    for (const r of rows) {
      counts.set(r.sid, (counts.get(r.sid) || 0) + 1);
      titles.set(r.sid, r.act);
    }
    const top = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6);
    const host = document.getElementById("right-chart-host");
    if (!top.length) {
      host.innerHTML = `<div class="empty-cell" style="padding:24px;">No matching laws.</div>`;
      document.getElementById("right-chart-caption").textContent = "";
      return;
    }

    const maxV = top[0][1] || 1;
    const W = 520;
    const H = 196;
    const labelW = 240;
    const barMax = 226;
    const bars = top
      .map(([sid, cnt], i) => {
        const y = 16 + i * 29;
        const bw = Math.max(4, Math.round((cnt / maxV) * barMax));
        const sel = state.selectedSid === sid;
        return `
          <g class="svg-clickable" data-bar-sid="${esc(sid)}">
            <title>${esc(titles.get(sid))} (${sid}): ${cnt} records</title>
            <text x="${labelW - 8}" y="${y + 13}" text-anchor="end" class="svg-node-label" font-weight="${sel ? "700" : "400"}">${esc(trunc(titles.get(sid), 34))}</text>
            <rect x="${labelW}" y="${y + 2}" width="${barMax}" height="14" rx="2" fill="var(--muted)" />
            <rect x="${labelW}" y="${y + 2}" width="${bw}" height="14" rx="2" fill="${sel ? "var(--chart-accent)" : "var(--chart-act)"}" />
            <text x="${labelW + barMax + 8}" y="${y + 13}" class="svg-num-label">${fmt(cnt)}</text>
          </g>`;
      })
      .join("");

    host.innerHTML = `<svg class="svg-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Most affected statutes">${bars}</svg>`;
    host.querySelectorAll("[data-bar-sid]").forEach((g) => {
      g.addEventListener("click", () => {
        const sid = g.dataset.barSid;
        state.selectedSid = state.selectedSid === sid ? "" : sid;
        state.page = 1;
        refreshView();
      });
    });
    document.getElementById("right-chart-caption").textContent =
      `Showing top ${top.length} of ${fmt(counts.size)} distinct laws matching the active filters.`;
  }

  function renderAtlas(baseRows) {
    const grid = document.getElementById("atlas-grid");
    grid.style.display = state.showAtlas ? "grid" : "none";
    if (!state.showAtlas) return;
    renderEraHistogram(baseRows);
    if (state.tab === "tier1" || state.tab === "logic") {
      renderCitationFlow(baseRows);
    } else if (state.tab === "hazards") {
      renderScopeAnatomy(baseRows);
    } else {
      renderTopLawsChart(baseRows);
    }
  }

  function buildHazardDiagramSvg(r) {
    const outerLbl = r.isc === "/" ? "Whole Instrument (/)" : `Outer Scope (${r.isc})`;
    return `
      <svg class="svg-chart" viewBox="0 0 780 124" role="img" aria-label="Lexical versus read-in binding schematic">
        <defs>
          <marker id="arr-solid" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--primary)" />
          </marker>
          <marker id="arr-alarm" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--alarm)" />
          </marker>
        </defs>
        <rect x="6" y="8" width="768" height="108" rx="4" fill="var(--background)" stroke="var(--rule)" stroke-width="1.2" />
        <text x="18" y="25" class="svg-axis-label" font-weight="700">${esc(outerLbl.toUpperCase())}</text>
        <rect x="20" y="34" width="290" height="68" rx="4" fill="var(--card)" stroke="var(--primary)" stroke-width="1.2" />
        <text x="32" y="54" class="svg-node-label" font-weight="700">Outer term: ${esc(trunc(r.it, 28))}</text>
        <text x="32" y="72" class="svg-axis-label">references inner term: ${esc(trunc(r.ct, 26))}</text>
        <text x="32" y="90" class="svg-axis-label">${esc(trunc(r.icit, 40))}</text>

        <rect x="440" y="22" width="320" height="84" rx="4" fill="var(--primary-tint)" stroke="var(--primary)" stroke-width="1.4" />
        <text x="452" y="40" class="svg-axis-label" font-weight="700">INNER SCOPE ${esc(r.sc.toUpperCase())}</text>
        <text x="452" y="60" class="svg-node-label" font-weight="700">Redefines: ${esc(trunc(r.ct, 24))} (${esc(r.cq)})</text>
        <text x="452" y="78" class="svg-axis-label">Uses outer term: ${esc(trunc(r.it, 26))}</text>
        <text x="452" y="95" class="svg-axis-label">${esc(trunc(r.ucit, 42))}</text>

        <path d="M 310 56 C 355 44, 395 44, 438 56" fill="none" stroke="var(--alarm)" stroke-width="1.8" stroke-dasharray="5 3" marker-end="url(#arr-alarm)" />
        <text x="374" y="42" text-anchor="middle" class="svg-axis-label" style="fill:var(--alarm);font-weight:700;">read-in</text>

        <path d="M 438 82 C 395 94, 355 94, 312 82" fill="none" stroke="var(--primary)" stroke-width="1.6" marker-end="url(#arr-solid)" />
        <text x="374" y="102" text-anchor="middle" class="svg-axis-label" style="fill:var(--primary);font-weight:700;">lexical lookup</text>
      </svg>`;
  }

  function buildIssueUrl(r, draft) {
    const snap = (state.summary && state.summary.snapshot_date) || "2026-12-09";
    const ds = datasetForTab(state.tab);
    const p = new URLSearchParams();
    p.set("template", "verification-review.yml");
    p.set("title", `[Verify] ${r.id} (${trunc(r.act, 48)})`);
    p.set("record_id", r.id);
    p.set("snapshot_date", snap);
    p.set("dataset", ds);
    p.set("verdict", draft.verdict);
    p.set("fp_reason", draft.fp_reason || "none");
    if (draft.rationale) p.set("rationale", draft.rationale.slice(0, 1000));
    return `${ISSUE_BASE}?${p.toString()}`;
  }

  function buildCommunityBadgeHtml(id) {
    const parts = [];
    const c = communityRecord(id);
    if (c && c.m) {
      parts.push(
        `<span class="community-pill maintainer" title="Maintainer sample audit (${esc(c.m.round)}): ${esc(c.m.verdict)}">Audit: ${esc(c.m.verdict.replace(/_/g, " "))}</span>`
      );
    }
    if (c && c.n > 0) {
      const cls = c.disputed ? "community-pill disputed" : "community-pill";
      const lbl = c.disputed
        ? `Disputed (${c.pos}/${c.neg})`
        : `${c.n} community (${c.pos}+/${c.neg}-)`;
      parts.push(
        `<span class="${cls}" title="Crowdsourced non-authoritative signal — does not alter Lean 4 proofs">${esc(lbl)}</span>`
      );
    }
    if (state.queue[id]) {
      parts.push(`<span class="community-pill queued" title="Saved in your local browser review queue">Queued locally</span>`);
    }
    return parts.join("");
  }

  function buildVerifyPanelHtml(r) {
    const isHaz = state.tab === "hazards";
    const c = communityRecord(r.id);
    const q = state.queue[r.id] || null;
    const verdictOpts = isHaz ? HAZARD_VERDICT_OPTS : FAULT_VERDICT_OPTS;
    const fpOpts = isHaz ? HAZARD_FP_OPTS : FAULT_FP_OPTS;
    const selVerdict = (q && q.verdict) || verdictOpts[0][0];
    const selFp = (q && q.fp_reason) || "none";
    const isNeg = selVerdict === "false_positive" || selVerdict === "not_real";
    const checkedSrc = q ? Boolean(q.checked_register_source) : false;
    const rationale = (q && q.rationale) || "";
    const issueUrl = buildIssueUrl(r, {
      verdict: selVerdict,
      fp_reason: isNeg ? selFp : "none",
      rationale
    });

    let tallyHtml = `<div class="verify-tally"><span>No accepted community reviews for this record yet.</span></div>`;
    if (c && (c.n > 0 || c.m)) {
      const bits = [];
      if (c.m) bits.push(`<strong>Maintainer sample (${esc(c.m.round)}):</strong> ${esc(c.m.verdict.replace(/_/g, " "))}`);
      if (c.n > 0) {
        const refLinks = (c.refs || [])
          .map((ref) => {
            const m = /^issue#(\d+)$/.exec(ref);
            return m
              ? `<a href="https://github.com/l0cka/lean-aus-law/issues/${m[1]}" target="_blank" rel="noopener">${esc(ref)}</a>`
              : `<span>${esc(ref)}</span>`;
          })
          .join(", ");
        bits.push(
          `<strong>Community (unverified):</strong> ${c.n} total · ${c.pos} confirm · ${c.neg} false positive · ${c.neu} neutral (${c.src} checked Register)${refLinks ? ` · ${refLinks}` : ""}`
        );
      }
      tallyHtml = `<div class="verify-tally">${bits.join(" &nbsp;|&nbsp; ")}</div>`;
    }

    return `
      <div class="verify-panel" data-verify-id="${esc(r.id)}">
        <div class="verify-panel-head">
          <h4>Contribute Independent Verification (Non-Authoritative)</h4>
          <span class="mono" style="font-size:0.72rem;color:var(--muted-foreground);">Record: ${esc(r.id)}</span>
        </div>
        <p class="verify-disclaimer">Submissions are triaged by maintainers (<code>accepted-intake</code>) to improve parser precision and empirical audit coverage. Community signals never alter Lean 4 proofs in <code>results/</code> and do not constitute legal advice.</p>
        ${tallyHtml}
        <div class="verify-form">
          <div class="verify-field">
            <label for="v-verdict-${esc(r.id)}">Your verdict</label>
            <select class="verify-select" id="v-verdict-${esc(r.id)}" data-v-field="verdict">
              ${verdictOpts.map(([k, lbl]) => `<option value="${k}" ${selVerdict === k ? "selected" : ""}>${esc(lbl)}</option>`).join("")}
            </select>
          </div>
          <div class="verify-field">
            <label for="v-fp-${esc(r.id)}">False-positive class (if applicable)</label>
            <select class="verify-select" id="v-fp-${esc(r.id)}" data-v-field="fp_reason" ${isNeg ? "" : "disabled"}>
              ${fpOpts.map(([k, lbl]) => `<option value="${k}" ${selFp === k ? "selected" : ""}>${esc(lbl)}</option>`).join("")}
            </select>
          </div>
          <div class="verify-field" style="grid-column: 1 / -1;">
            <label for="v-note-${esc(r.id)}">Optional public rationale (citation or parser note — no confidential text)</label>
            <input class="verify-input" id="v-note-${esc(r.id)}" data-v-field="rationale" type="text" maxlength="1000" value="${esc(rationale)}" placeholder="e.g. Checked s 71 on legislation.gov.au — local definition applies only to Part VIII..." />
            <label class="verify-check">
              <input type="checkbox" data-v-field="checked_register_source" ${checkedSrc ? "checked" : ""} />
              <span>I opened the linked <code>legislation.gov.au</code> compilation and checked the full text</span>
            </label>
          </div>
          <div class="verify-actions">
            <a class="btn-primary" data-v-issue href="${esc(issueUrl)}" target="_blank" rel="noopener">Submit via GitHub Issue &#8599;</a>
            <button type="button" class="btn-outline" data-v-queue>${q ? "Update in Review Queue" : "Add to Batch Queue"}</button>
            <span class="verify-feedback" data-v-status>${q ? "Saved in local queue" : ""}</span>
          </div>
        </div>
      </div>`;
  }

  function buildDetailHtml(r) {
    const isHaz = state.tab === "hazards";
    if (isHaz) {
      const outerLbl = r.isc === "/" ? "Whole instrument (/)" : r.isc;
      return `
        <div class="sheet-diagram">${buildHazardDiagramSvg(r)}</div>
        <div class="sheet-grid">
          <div class="sheet-box">
            <h4>1. Outer Definition (${esc(outerLbl)})</h4>
            <div class="sheet-cite">${esc(r.icit)}</div>
            <div class="excerpt">${highlight(r.itxt, r.ct)}</div>
          </div>
          <div class="sheet-box">
            <h4>2. Local Redefinition at ${esc(r.sc)} (${esc(r.cq)})</h4>
            <div class="sheet-cite">${esc(r.ccit)}</div>
            <div class="excerpt">${highlight(r.ctxt, r.ct)}</div>
          </div>
          <div class="sheet-box">
            <h4>3. Usage Site Inside ${esc(r.sc)}</h4>
            <div class="sheet-cite">${esc(r.ucit)}</div>
            <div class="excerpt">${highlight(r.utxt, r.it)}</div>
          </div>
        </div>
        <div class="question-banner">
          <strong>Interpretive question:</strong> When applying <em>${esc(r.it)}</em> in <code>${esc(r.sc)}</code>, does <em>${esc(r.ct)}</em> take its local <code>${esc(r.sc)}</code> meaning (<strong>read-in</strong>) or its <code>${esc(r.isc)}</code> meaning (<strong>lexical</strong>)?
        </div>
        <div class="sheet-footer">
          <div class="thm-box"><span>${esc(r.thm)}</span><button type="button" class="copy-btn" data-copy="${esc(r.thm)}">Copy theorem</button></div>
          <a class="btn-outline" href="${esc(r.url)}" target="_blank" rel="noopener">Open ${esc(r.cid)} on legislation.gov.au &#8599;</a>
        </div>
        ${buildVerifyPanelHtml(r)}`;
    }
    const thmBlock = r.thm
      ? `<div class="thm-box"><span>${esc(r.thm)}</span><button type="button" class="copy-btn" data-copy="${esc(r.thm)}">Copy theorem</button></div>`
      : `<span class="mono">Federal Register / OPC Endnote 4 mechanical record</span>`;
    return `
      <div class="sheet-grid">
        <div class="sheet-box">
          <h4>Source Provision &amp; Verbatim Excerpt</h4>
          <div class="sheet-cite">${esc(r.cit)} &middot; ${esc(r.sid)} (${esc(r.yr)})</div>
          <div class="excerpt">${highlight(r.txt || r.raw, r.raw)}</div>
        </div>
        <div class="sheet-box">
          <h4>Target &amp; Diagnostic Witness</h4>
          ${r.tact ? `<div class="sheet-cite">Target: ${esc(r.tact)}${r.tpath ? ` · <span class="mono">${esc(r.tpath)}</span>` : ""}</div>` : ""}
          <p style="margin:0 0 8px;">${esc(r.ev)}</p>
          <div class="law-sub">Matched reference: <span class="mono">${esc(r.raw)}</span></div>
        </div>
      </div>
      <div class="sheet-footer">
        ${thmBlock}
        <a class="btn-outline" href="${esc(r.url)}" target="_blank" rel="noopener">Open ${esc(r.cid)} on legislation.gov.au &#8599;</a>
      </div>
      ${buildVerifyPanelHtml(r)}`;
  }

  function renderQueueDrawer() {
    const items = Object.values(state.queue).sort((a, b) => (b.saved_at || "").localeCompare(a.saved_at || ""));
    const toggle = document.getElementById("queue-toggle");
    toggle.textContent = `Review Queue (${items.length})`;
    const dlBtn = document.getElementById("queue-download");
    dlBtn.disabled = items.length === 0;
    const list = document.getElementById("queue-list");
    if (!items.length) {
      list.innerHTML = `<div class="empty-cell" style="padding:14px;">No reviews queued yet. Expand any row and click <strong>Add to Batch Queue</strong>.</div>`;
      return;
    }
    list.innerHTML = items
      .map(
        (it) => `
        <div class="queue-item">
          <div>
            <strong>${esc(it.act || it.record_id)}</strong>
            <span class="mono" style="margin-left:8px;color:var(--muted-foreground);">${esc(it.record_id)} · ${esc(it.dataset)}</span>
            <span class="community-pill" style="margin-left:8px;">${esc(it.verdict)}${it.fp_reason ? ` (${esc(it.fp_reason)})` : ""}</span>
          </div>
          <button type="button" class="link-btn" data-q-remove="${esc(it.record_id)}">Remove</button>
        </div>`
      )
      .join("");
    list.querySelectorAll("[data-q-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        delete state.queue[btn.dataset.qRemove];
        saveQueue();
        renderQueueDrawer();
        refreshView();
      });
    });
  }

  function downloadQueuePack() {
    const items = Object.values(state.queue);
    if (!items.length) return;
    const snap = (state.summary && state.summary.snapshot_date) || "2026-12-09";
    const subNote = (document.getElementById("queue-submitter").value || "").trim();
    const payload = {
      schema_version: 1,
      snapshot_date: snap,
      exported_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
      submitter_note: subNote,
      reviews: items.map((it) => ({
        record_id: it.record_id,
        dataset: it.dataset,
        verdict: it.verdict,
        fp_reason: it.fp_reason || null,
        checked_register_source: Boolean(it.checked_register_source),
        rationale: (it.rationale || "").slice(0, 1000)
      }))
    };
    const blob = new Blob([JSON.stringify(payload, null, 2) + "\n"], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    const slug = (subNote || "reviewer").toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || "reviewer";
    a.download = `reviews-${snap}-${slug}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function wireVerifyPanels(root, rows) {
    const byId = new Map(rows.map((r) => [r.id, r]));
    root.querySelectorAll("[data-verify-id]").forEach((panel) => {
      const r = byId.get(panel.dataset.verifyId);
      if (!r) return;
      panel.addEventListener("click", (ev) => ev.stopPropagation());
      const vSel = panel.querySelector('[data-v-field="verdict"]');
      const fpSel = panel.querySelector('[data-v-field="fp_reason"]');
      const noteInp = panel.querySelector('[data-v-field="rationale"]');
      const srcChk = panel.querySelector('[data-v-field="checked_register_source"]');
      const issueLink = panel.querySelector("[data-v-issue]");
      const queueBtn = panel.querySelector("[data-v-queue]");
      const statusEl = panel.querySelector("[data-v-status]");

      const currentDraft = () => {
        const verdict = vSel.value;
        const isNeg = verdict === "false_positive" || verdict === "not_real";
        fpSel.disabled = !isNeg;
        const fp_reason = isNeg && fpSel.value !== "none" ? fpSel.value : null;
        return {
          record_id: r.id,
          act: r.act,
          dataset: datasetForTab(state.tab),
          verdict,
          fp_reason,
          checked_register_source: Boolean(srcChk.checked),
          rationale: (noteInp.value || "").trim().slice(0, 1000),
          saved_at: new Date().toISOString().replace(/\.\d{3}Z$/, "Z")
        };
      };

      const syncLink = () => {
        issueLink.href = buildIssueUrl(r, currentDraft());
      };

      [vSel, fpSel, noteInp, srcChk].forEach((el) => {
        el.addEventListener("input", syncLink);
        el.addEventListener("change", syncLink);
      });

      queueBtn.addEventListener("click", () => {
        const draft = currentDraft();
        state.queue[r.id] = draft;
        saveQueue();
        renderQueueDrawer();
        refreshView();
      });
    });
  }

  function wireCopyButtons(root) {
    root.querySelectorAll("[data-copy]").forEach((btn) => {
      btn.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        try {
          await navigator.clipboard.writeText(btn.dataset.copy);
          btn.textContent = "Copied";
          setTimeout(() => {
            btn.textContent = "Copy theorem";
          }, 1300);
        } catch {
          btn.textContent = "Select text";
        }
      });
    });
  }

  function renderLedger() {
    const isHaz = state.tab === "hazards";
    const sorted = [...state.filtered].sort((a, b) => {
      if (state.sortKey === "yr") return ((a.yr || 0) - (b.yr || 0)) * state.sortDir;
      const av = String(a[state.sortKey] || "").toLowerCase();
      const bv = String(b[state.sortKey] || "").toLowerCase();
      return av < bv ? -state.sortDir : av > bv ? state.sortDir : 0;
    });

    const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
    const start = (state.page - 1) * PAGE_SIZE;
    const slice = sorted.slice(start, start + PAGE_SIZE);
    const qTerm = state.query.trim();
    const host = document.getElementById("ledger-container");

    if (!slice.length) {
      host.innerHTML = `<div class="ledger-wrap"><div class="empty-cell">No matching records for the active filters.</div></div>`;
    } else if (state.viewMode === "cards") {
      host.innerHTML =
        `<div class="cards-grid">` +
        slice
          .map((r) => {
            const meta = KIND_META[rowKind(r)] || { label: rowKind(r), pill: "pill-neutral" };
            return `
              <article class="record-card">
                <div class="record-card-head">
                  <div>
                    <span class="law-title">${highlight(r.act, qTerm)}</span>
                    <span class="law-sub mono">${esc(r.sid)} · ${esc(r.yr)} · ${r.li ? "Legislative Instrument" : "Principal Act"}</span>
                  </div>
                  <span class="pill ${meta.pill}">${esc(meta.label)}</span>
                </div>
                ${buildDetailHtml(r)}
              </article>`;
          })
          .join("") +
        `</div>`;
      wireCopyButtons(host);
      wireVerifyPanels(host, slice);
    } else {
      const cols = isHaz
        ? [
            { key: "act", label: "Instrument" },
            { key: "yr", label: "Year" },
            { key: "sc", label: "Scope" },
            { key: "it", label: "Outer Term" },
            { key: "ct", label: "Redefined Term" },
            { key: "cq", label: "Form" },
            { key: "thm", label: "Proof" }
          ]
        : [
            { key: "act", label: "Statute & Provision" },
            { key: "yr", label: "Year" },
            { key: "k", label: "Finding Kind" },
            { key: "raw", label: "Reference / Evidence" },
            { key: "thm", label: "Verification" }
          ];

      const headHtml = cols
        .map((c) => {
          const arrow = state.sortKey === c.key ? (state.sortDir === 1 ? " ↑" : " ↓") : "";
          return `<th data-sort="${c.key}">${esc(c.label)}${arrow}</th>`;
        })
        .join("");

      const rowsHtml = [];
      for (const r of slice) {
        const exp = state.expandedId === r.id;
        const meta = KIND_META[rowKind(r)] || { label: rowKind(r), pill: "pill-neutral" };
        const commHtml = buildCommunityBadgeHtml(r.id);
        const verHtml = (r.thm
          ? `<span class="verified-cell"><span class="verified-dot">✓</span>axioms = []</span>`
          : `<span class="mono" style="color:var(--muted-foreground);">Register / OPC</span>`) + (commHtml ? `<div>${commHtml}</div>` : "");
        if (isHaz) {
          rowsHtml.push(`
            <tr class="row-item ${exp ? "expanded" : ""}" data-id="${esc(r.id)}" tabindex="0">
              <td><span class="law-title">${highlight(r.act, qTerm)}</span><span class="law-sub mono">${esc(r.sid)} · ${r.li ? "LI" : "Act"}</span></td>
              <td class="mono">${esc(r.yr)}</td>
              <td class="mono">${highlight(r.sc, qTerm)}</td>
              <td><strong>${highlight(r.it, qTerm)}</strong></td>
              <td><strong>${highlight(r.ct, qTerm)}</strong></td>
              <td><span class="pill ${meta.pill}">${esc(meta.label)}</span></td>
              <td>${verHtml}</td>
            </tr>`);
        } else {
          const provShort = r.cit.replace(r.act, "").trim() || r.cit;
          rowsHtml.push(`
            <tr class="row-item ${exp ? "expanded" : ""}" data-id="${esc(r.id)}" tabindex="0">
              <td><span class="law-title">${highlight(r.act, qTerm)}</span><span class="law-sub">${highlight(provShort, qTerm)} · <span class="mono">${esc(r.sid)}</span></span></td>
              <td class="mono">${esc(r.yr)}</td>
              <td><span class="pill ${meta.pill}">${esc(meta.label)}</span>${r.ctx === "transitional" ? '<span class="law-sub">transitional</span>' : ""}</td>
              <td><strong>${highlight(trunc(r.raw, 92), qTerm)}</strong><span class="law-sub">${highlight(trunc(r.ev, 115), qTerm)}</span></td>
              <td>${verHtml}</td>
            </tr>`);
        }
        if (exp) {
          rowsHtml.push(`<tr class="detail-tr"><td colspan="${cols.length}">${buildDetailHtml(r)}</td></tr>`);
        }
      }

      host.innerHTML = `<div class="ledger-wrap"><table class="ledger"><thead><tr>${headHtml}</tr></thead><tbody>${rowsHtml.join("")}</tbody></table></div>`;
      host.querySelectorAll("[data-sort]").forEach((th) => {
        th.addEventListener("click", () => {
          if (state.sortKey === th.dataset.sort) state.sortDir *= -1;
          else {
            state.sortKey = th.dataset.sort;
            state.sortDir = 1;
          }
          state.page = 1;
          renderLedger();
        });
      });
      host.querySelectorAll("tr.row-item").forEach((tr) => {
        const toggle = () => {
          state.expandedId = state.expandedId === tr.dataset.id ? null : tr.dataset.id;
          renderLedger();
        };
        tr.addEventListener("click", toggle);
        tr.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            toggle();
          }
        });
      });
      wireCopyButtons(host);
      wireVerifyPanels(host, slice);
    }

    document.getElementById("results-summary").textContent =
      `${fmt(sorted.length)} results · showing ${sorted.length ? fmt(start + 1) : 0}–${fmt(Math.min(start + PAGE_SIZE, sorted.length))}`;
    document.getElementById("page-info").textContent = `Page ${fmt(state.page)} of ${fmt(totalPages)}`;
    document.getElementById("prev-page").disabled = state.page <= 1;
    document.getElementById("next-page").disabled = state.page >= totalPages;
  }

  async function refreshView() {
    syncHash();
    renderTabs();
    let baseRows;
    try {
      baseRows = await getActiveDataset();
    } catch (err) {
      document.getElementById("ledger-container").innerHTML =
        `<div class="ledger-wrap"><div class="empty-cell">Failed to load data: ${esc(err.message)}</div></div>`;
      return;
    }
    renderSidebarFacets(baseRows);
    renderAtlas(baseRows);
    state.filtered = filterRows(baseRows);
    renderLedger();
  }

  function switchTab(tabId) {
    if (state.tab === tabId) return;
    state.tab = tabId;
    state.kind = "all";
    state.scopeKind = "all";
    state.selectedSid = "";
    state.selectedTarget = "";
    state.expandedId = null;
    state.page = 1;
    state.sortKey = "act";
    state.sortDir = 1;
    refreshView();
  }

  function exportCsv() {
    const isHaz = state.tab === "hazards";
    const cols = isHaz
      ? [
          ["hazard_id", "id"],
          ["year", "yr"],
          ["source_series_id", "sid"],
          ["source_act_title", "act"],
          ["scope_path", "sc"],
          ["inherited_term", "it"],
          ["changed_term", "ct"],
          ["changed_qualifier", "cq"],
          ["usage_citation", "ucit"],
          ["lean_theorem", "thm"],
          ["register_url", "url"]
        ]
      : [
          ["fault_id", "id"],
          ["year", "yr"],
          ["kind", "k"],
          ["context", "ctx"],
          ["source_series_id", "sid"],
          ["source_act_title", "act"],
          ["source_citation", "cit"],
          ["raw_reference_text", "raw"],
          ["target_act_title", "tact"],
          ["evidence", "ev"],
          ["lean_theorem", "thm"],
          ["register_url", "url"]
        ];
    const cell = (v) => `"${String(v == null ? "" : v).replace(/"/g, '""')}"`;
    const lines = [cols.map(([h]) => h).join(",")];
    for (const r of state.filtered) lines.push(cols.map(([, k]) => cell(r[k])).join(","));
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `lean-aus-law-${state.tab}-filtered.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async function init() {
    initTheme();
    parseHash();

    const searchInput = document.getElementById("search-input");
    const clearBtn = document.getElementById("search-clear");
    searchInput.value = state.query;
    clearBtn.classList.toggle("visible", Boolean(state.query));

    let timer = null;
    searchInput.addEventListener("input", () => {
      state.query = searchInput.value;
      clearBtn.classList.toggle("visible", Boolean(state.query));
      clearTimeout(timer);
      timer = setTimeout(() => {
        state.page = 1;
        state.expandedId = null;
        refreshView();
      }, 120);
    });

    clearBtn.addEventListener("click", () => {
      state.query = "";
      searchInput.value = "";
      clearBtn.classList.remove("visible");
      state.page = 1;
      refreshView();
    });

    document.getElementById("clear-all-btn").addEventListener("click", () => {
      state.query = "";
      state.kind = "all";
      state.scopeKind = "all";
      state.inst = "all";
      state.era = "all";
      state.decade = null;
      state.reviewStatus = "all";
      state.selectedSid = "";
      state.selectedTarget = "";
      state.includeTransitional = false;
      state.page = 1;
      state.expandedId = null;
      searchInput.value = "";
      clearBtn.classList.remove("visible");
      refreshView();
    });

    const mobToggle = document.getElementById("mobile-filter-toggle");
    const sidebar = document.getElementById("sidebar");
    mobToggle.addEventListener("click", () => {
      const open = sidebar.classList.toggle("open");
      mobToggle.setAttribute("aria-expanded", String(open));
    });

    const atlasBtn = document.getElementById("toggle-atlas-btn");
    atlasBtn.addEventListener("click", () => {
      state.showAtlas = !state.showAtlas;
      atlasBtn.textContent = state.showAtlas ? "Hide charts" : "Show charts";
      refreshView();
    });

    document.querySelectorAll("[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.viewMode = btn.dataset.view;
        document.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("active", b === btn));
        renderLedger();
      });
    });

    document.getElementById("export-csv-btn").addEventListener("click", exportCsv);
    document.getElementById("random-verify-btn").addEventListener("click", () => {
      const pool = state.filtered.filter((r) => !state.queue[r.id] && (!communityRecord(r.id) || communityRecord(r.id).n === 0));
      const source = pool.length ? pool : state.filtered;
      if (!source.length) return;
      const pick = source[Math.floor(Math.random() * source.length)];
      const sorted = [...state.filtered].sort((a, b) => {
        if (state.sortKey === "yr") return ((a.yr || 0) - (b.yr || 0)) * state.sortDir;
        const av = String(a[state.sortKey] || "").toLowerCase();
        const bv = String(b[state.sortKey] || "").toLowerCase();
        return av < bv ? -state.sortDir : av > bv ? state.sortDir : 0;
      });
      const idx = sorted.findIndex((r) => r.id === pick.id);
      if (idx >= 0) {
        state.page = Math.floor(idx / PAGE_SIZE) + 1;
        state.expandedId = pick.id;
        renderLedger();
        const rowEl = document.querySelector(`tr.row-item[data-id="${CSS.escape(pick.id)}"]`);
        if (rowEl) rowEl.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });

    const queueToggle = document.getElementById("queue-toggle");
    const queueDrawer = document.getElementById("queue-drawer");
    const setDrawer = (open) => {
      queueDrawer.hidden = !open;
      queueToggle.setAttribute("aria-expanded", String(open));
    };
    queueToggle.addEventListener("click", () => setDrawer(queueDrawer.hidden));
    document.getElementById("queue-close").addEventListener("click", () => setDrawer(false));
    document.getElementById("queue-download").addEventListener("click", downloadQueuePack);
    document.getElementById("queue-clear").addEventListener("click", () => {
      state.queue = {};
      saveQueue();
      renderQueueDrawer();
      refreshView();
    });
    document.getElementById("prev-page").addEventListener("click", () => {
      if (state.page > 1) {
        state.page -= 1;
        state.expandedId = null;
        renderLedger();
      }
    });
    document.getElementById("next-page").addEventListener("click", () => {
      state.page += 1;
      state.expandedId = null;
      renderLedger();
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.key === "/" && document.activeElement !== searchInput) {
        ev.preventDefault();
        searchInput.focus();
      } else if (ev.key === "Escape" && document.activeElement === searchInput && state.query) {
        clearBtn.click();
      }
    });

    window.addEventListener("hashchange", () => {
      parseHash();
      searchInput.value = state.query;
      clearBtn.classList.toggle("visible", Boolean(state.query));
      refreshView();
    });

    loadQueue();
    renderQueueDrawer();
    state.summary = await fetchJson("summary.json");
    try {
      state.community = await fetchJson("community.json");
    } catch {
      state.community = { records: {}, generated_from: {}, disclaimer: "" };
    }
    renderHeaderStats();
    await refreshView();
  }

  init().catch((err) => {
    document.getElementById("ledger-container").innerHTML =
      `<div class="ledger-wrap"><div class="empty-cell">Initialisation error: ${esc(err.message)}</div></div>`;
  });
})();
