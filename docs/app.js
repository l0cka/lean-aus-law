(() => {
  const PAGE_SIZE = 50;

  const KIND_META = {
    repealed_target_act: { label: "Repealed Act / Sunsetted LI", badge: "badge-terracotta" },
    dangling_external_ref: { label: "Missing External Provision", badge: "badge-terracotta" },
    repealed_target_provision: { label: "Repealed External Provision", badge: "badge-gold" },
    repealed_internal_ref: { label: "Repealed Internal Provision", badge: "badge-gold" },
    phantom_imported_definition: { label: "Phantom Imported Definition", badge: "badge-terracotta" },
    numeric_boundary_gap: { label: "Strict Numeric Boundary Gap", badge: "badge-gold" },
    outdated_short_title_ref: { label: "Superseded Short Title", badge: "badge-gold" },
    unincorporated_commenced_amendments: { label: "Unincorporated Amendments", badge: "badge-navy" },
    duplicate_definition_in_scope: { label: "Duplicate Definition in Scope", badge: "badge-teal" },
    opc_misdescribed_amendment_unincorporated: { label: "OPC (md not incorp)", badge: "badge-terracotta" },
    opc_misdescribed_amendment: { label: "OPC (md) Editorial Patch", badge: "badge-gold" },
    missing_dictionary_term: { label: "Missing Dictionary Term", badge: "badge-navy" },
    dangling_internal_ref: { label: "Dangling Internal Ref (AST)", badge: "badge-navy" },
    duplicate_sibling_number: { label: "Duplicate Sibling Number (AST)", badge: "badge-navy" },
    means: { label: "means (replaces)", badge: "badge-terracotta" },
    includes: { label: "includes (adds)", badge: "badge-teal" },
    excludes: { label: "does not include (narrows)", badge: "badge-gold" },
    import: { label: "imported meaning", badge: "badge-navy" },
    signpost: { label: "signpost", badge: "badge-navy" },
    other: { label: "other (replaces)", badge: "badge-navy" }
  };

  const TABS = [
    {
      id: "tier1",
      label: "Tier 1 Live Faults",
      banner:
        "<strong>High-Precision Live Cross-Reference Defects (~94–97% blind-audit verified):</strong> Active provisions citing repealed Acts/instruments or missing/repealed sections. Every row carries a zero-axiom Lean 4 theorem in <code>AusLaw.Proofs.*</code>.",
      warn: false
    },
    {
      id: "logic",
      label: "Tier 1B Logic Proofs",
      banner:
        "<strong>Formal Logic &amp; Definition-Graph Proofs (100% hand-audited):</strong> 19 zero-occurrence <code>phantom_imported_definition</code> theorems (importing terms that appear zero times in the target law) plus 2 strict boundary-gap pairs (both benign in prose). 0 circular definitions and 0 unsatisfiable intervals across 1.55M provisions.",
      warn: false
    },
    {
      id: "mechanical",
      label: "Tier 2 OPC & Register",
      banner:
        "<strong>Official Federal Register &amp; OPC Endnote 4 Mechanical Findings:</strong> Superseded short titles, commenced amendments not yet compiled as at 2026-12-09, duplicate definitions in one scope, and official Parliamentary drafting misfires (<code>(md not incorp)</code> and <code>(md)</code>).",
      warn: false
    },
    {
      id: "hazards",
      label: "Binding Hazards",
      banner:
        "<strong>Scoped Definition Binding Hazards (not drafting faults · 80% real on Round 4 source audit):</strong> Places where an outer definition uses a term redefined inside a Part, Division, or section. <code>AusLaw/Theory/Binding.lean</code> and <code>KernelBridge.lean</code> prove with zero axioms that these are the only sites where lexical vs read-in binding can change a result.",
      warn: false
    },
    {
      id: "tier3",
      label: "Tier 3 Broad AST",
      banner:
        "<strong>Precision Caveat — Broad Structural AST Proofs:</strong> Every row is proved against the extracted AST in Lean 4, but non-OPC agency Word templates, technical standards, method statements, and munitions lists mix structural formatting noise with genuine internal cross-reference bugs.",
      warn: true
    }
  ];

  const state = {
    summary: null,
    cache: {},
    tab: "tier1",
    query: "",
    kind: "all",
    inst: "all",
    includeTransitional: false,
    selectedSid: "",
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

  function parseHash() {
    const raw = (window.location.hash || "").replace(/^#/, "");
    if (!raw) return;
    const [tabPart, queryPart] = raw.split("?");
    if (TABS.some((t) => t.id === tabPart)) {
      state.tab = tabPart;
    }
    if (queryPart) {
      const params = new URLSearchParams(queryPart);
      state.query = params.get("q") || "";
      state.kind = params.get("kind") || "all";
      state.inst = params.get("inst") || "all";
      state.selectedSid = params.get("sid") || "";
      if (params.get("tr") === "1") state.includeTransitional = true;
    }
  }

  function syncHash() {
    const params = new URLSearchParams();
    if (state.query) params.set("q", state.query);
    if (state.kind !== "all") params.set("kind", state.kind);
    if (state.inst !== "all") params.set("inst", state.inst);
    if (state.selectedSid) params.set("sid", state.selectedSid);
    if (state.includeTransitional && (state.tab === "tier1" || state.tab === "tier3")) {
      params.set("tr", "1");
    }
    const qs = params.toString();
    const next = `#${state.tab}${qs ? "?" + qs : ""}`;
    if (window.location.hash !== next) {
      history.replaceState(null, "", next);
    }
  }

  function renderKpis() {
    const s = state.summary;
    const ex = s.explorer;
    document.getElementById("hero-subtitle").textContent =
      `${fmt(s.corpus.in_force_compilations_parsed)} in-force Commonwealth laws parsed (${fmt(s.corpus.active_provisions)} active provisions · ${fmt(s.corpus.resolved_citations_checked)} citations · ${fmt(s.corpus.definitions_extracted)} definitions) as at ${s.snapshot_date}.`;

    const cards = [
      {
        accent: "accent-terracotta",
        value: fmt(ex.tier1_operative_total),
        label: "Tier 1 Live Cross-Ref Faults",
        meta: `${fmt(ex.tier1_operative_acts)} Acts · ${fmt(ex.tier1_operative_instruments)} LIs (~95% audited)`,
        tab: "tier1"
      },
      {
        accent: "accent-navy",
        value: `${fmt(s.by_kind.proved.phantom_imported_definition)} / ${fmt(s.by_kind.proved.phantom_imported_definition)}`,
        label: "Phantom Imported Defs",
        meta: "100% hand-audited · 0 cycles",
        tab: "logic"
      },
      {
        accent: "accent-gold",
        value: fmt(ex.tier2_mechanical_total),
        label: "OPC & Register Faults",
        meta: "65 (md not incorp) · 654 old titles",
        tab: "mechanical"
      },
      {
        accent: "accent-teal",
        value: fmt(ex.hazards_total),
        label: "Scoped Binding Hazards",
        meta: `${fmt(s.hazards.instruments_affected)} laws · 80% real (Round 4)`,
        tab: "hazards"
      },
      {
        accent: "accent-navy",
        value: fmt(s.verification.zero_axiom_theorems_total),
        label: "Zero-Axiom Lean 4 Theorems",
        meta: "rfl only · axioms = []",
        tab: "tier1"
      }
    ];

    const grid = document.getElementById("kpi-grid");
    grid.innerHTML = cards
      .map(
        (c) => `
        <button type="button" class="kpi-card ${c.accent}" data-jump="${c.tab}">
          <div class="kpi-value">${esc(c.value)}</div>
          <div class="kpi-label">${esc(c.label)}</div>
          <div class="kpi-meta">${esc(c.meta)}</div>
        </button>`
      )
      .join("");
    grid.querySelectorAll("[data-jump]").forEach((btn) => {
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
    const bar = document.getElementById("tabs-bar");
    bar.innerHTML = TABS.map(
      (t) => `
      <button type="button" role="tab" aria-selected="${state.tab === t.id}" class="tab-btn ${state.tab === t.id ? "active" : ""}" data-tab="${t.id}">
        <span>${esc(t.label)}</span>
        <span class="tab-count">${fmt(counts[t.id])}</span>
      </button>`
    ).join("");
    bar.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    const active = TABS.find((t) => t.id === state.tab);
    const banner = document.getElementById("tab-banner");
    banner.className = `tab-banner${active.warn ? " warn" : ""}`;
    banner.innerHTML = active.banner;

    const trWrap = document.getElementById("transitional-wrap");
    const trInput = document.getElementById("transitional-toggle");
    if (state.tab === "tier1" || state.tab === "tier3" || state.tab === "hazards") {
      trWrap.style.display = "inline-flex";
      trInput.checked = state.includeTransitional;
    } else {
      trWrap.style.display = "none";
    }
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

  function renderPills(baseRows) {
    const qLower = state.query.trim().toLowerCase();
    const counts = new Map();
    let total = 0;
    for (const r of baseRows) {
      if (state.inst === "act" && r.li) continue;
      if (state.inst === "li" && !r.li) continue;
      if (state.selectedSid && r.sid !== state.selectedSid) continue;
      if (!rowMatchesQuery(r, qLower)) continue;
      const k = rowKind(r);
      counts.set(k, (counts.get(k) || 0) + 1);
      total += 1;
    }

    const sortedKinds = [...counts.entries()].sort((a, b) => b[1] - a[1]);
    const container = document.getElementById("kind-pills");
    const allPill = `<button type="button" class="pill-btn ${state.kind === "all" ? "active" : ""}" data-kind="all">All <span class="pill-cnt">${fmt(total)}</span></button>`;
    const kindPills = sortedKinds
      .map(([k, cnt]) => {
        const meta = KIND_META[k] || { label: k };
        return `<button type="button" class="pill-btn ${state.kind === k ? "active" : ""}" data-kind="${esc(k)}">${esc(meta.label)} <span class="pill-cnt">${fmt(cnt)}</span></button>`;
      })
      .join("");
    container.innerHTML = allPill + kindPills;
    container.querySelectorAll("[data-kind]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.kind = btn.dataset.kind;
        state.page = 1;
        state.expandedId = null;
        refreshView();
      });
    });
  }

  function renderTopChart(rows) {
    const counts = new Map();
    const titles = new Map();
    for (const r of rows) {
      counts.set(r.sid, (counts.get(r.sid) || 0) + 1);
      titles.set(r.sid, r.act);
    }
    const top = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    const list = document.getElementById("bar-list");
    const card = document.getElementById("chart-card");
    if (!top.length) {
      card.style.display = "none";
      return;
    }
    card.style.display = "block";
    const maxVal = top[0][1] || 1;
    list.innerHTML = top
      .map(([sid, cnt]) => {
        const pct = Math.max(2, Math.round((cnt / maxVal) * 100));
        const selected = state.selectedSid === sid;
        return `
          <button type="button" class="bar-row ${selected ? "selected" : ""}" data-sid="${esc(sid)}" title="${esc(titles.get(sid))} (${esc(sid)})">
            <span class="bar-label">${esc(titles.get(sid))}</span>
            <span class="bar-track"><span class="bar-fill" style="width:${pct}%"></span></span>
            <span class="bar-num">${fmt(cnt)}</span>
          </button>`;
      })
      .join("");
    list.querySelectorAll("[data-sid]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.selectedSid = state.selectedSid === btn.dataset.sid ? "" : btn.dataset.sid;
        state.page = 1;
        state.expandedId = null;
        refreshView();
      });
    });
  }

  function renderChips() {
    const chips = [];
    if (state.selectedSid) {
      chips.push(`<button type="button" class="chip" data-clear="sid">Law: ${esc(state.selectedSid)} &times;</button>`);
    }
    if (state.kind !== "all") {
      const lbl = (KIND_META[state.kind] || { label: state.kind }).label;
      chips.push(`<button type="button" class="chip" data-clear="kind">Filter: ${esc(lbl)} &times;</button>`);
    }
    if (state.inst !== "all") {
      chips.push(`<button type="button" class="chip" data-clear="inst">${state.inst === "act" ? "Principal Acts" : "Legislative Instruments"} &times;</button>`);
    }
    if (state.query.trim()) {
      chips.push(`<button type="button" class="chip" data-clear="query">Query: "${esc(state.query.trim())}" &times;</button>`);
    }
    const wrap = document.getElementById("active-chips");
    wrap.innerHTML = chips.join("");
    wrap.querySelectorAll("[data-clear]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const what = btn.dataset.clear;
        if (what === "sid") state.selectedSid = "";
        if (what === "kind") state.kind = "all";
        if (what === "inst") {
          state.inst = "all";
          document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.inst === "all"));
        }
        if (what === "query") {
          state.query = "";
          document.getElementById("search-input").value = "";
          document.getElementById("search-clear").classList.remove("visible");
        }
        state.page = 1;
        refreshView();
      });
    });
  }

  function buildFaultDetail(r) {
    const thmHtml = r.thm
      ? `<div class="theorem-pill"><span>${esc(r.thm)}</span><button type="button" class="copy-btn" data-copy="${esc(r.thm)}">Copy theorem</button></div>`
      : `<span class="mono">Mechanical AST / Federal Register finding</span>`;

    return `
      <div class="detail-grid">
        <div class="detail-box">
          <h4>Source Provision &amp; Verbatim Excerpt</h4>
          <div class="cite-line">${esc(r.cit)} (${esc(r.sid)} · ${esc(r.cid)})</div>
          <div class="excerpt-quote">${highlight(r.txt || r.raw, r.raw)}</div>
        </div>
        <div class="detail-box">
          <h4>Target &amp; Diagnostic Evidence</h4>
          ${r.tact ? `<div class="cite-line">Target: ${esc(r.tact)}${r.tpath ? ` · <span class="mono">${esc(r.tpath)}</span>` : ""}</div>` : ""}
          <p>${esc(r.ev)}</p>
          <p style="margin-top:8px;font-size:12px;color:var(--muted);">Raw match: <span class="mono">${esc(r.raw)}</span></p>
        </div>
      </div>
      <div class="detail-actions">
        ${thmHtml}
        <a class="btn-link" href="${esc(r.url)}" target="_blank" rel="noopener">Open ${esc(r.cid)} on legislation.gov.au &#8599;</a>
      </div>`;
  }

  function buildHazardDetail(r) {
    const outerScopeLabel = r.isc === "/" ? "whole instrument (/)" : r.isc;
    return `
      <div class="detail-grid">
        <div class="detail-box">
          <h4>1. Outer Definition (${esc(outerScopeLabel)})</h4>
          <div class="cite-line">${esc(r.icit)}</div>
          <div class="excerpt-quote">${highlight(r.itxt, r.ct)}</div>
        </div>
        <div class="detail-box">
          <h4>2. Local Redefinition at ${esc(r.sc)} (${esc(r.cq)})</h4>
          <div class="cite-line">${esc(r.ccit)}</div>
          <div class="excerpt-quote">${highlight(r.ctxt, r.ct)}</div>
        </div>
        <div class="detail-box">
          <h4>3. Usage Site Inside ${esc(r.sc)}</h4>
          <div class="cite-line">${esc(r.ucit)}</div>
          <div class="excerpt-quote">${highlight(r.utxt, r.it)}</div>
        </div>
      </div>
      <div class="question-box">
        <strong>Interpretive question:</strong> When <em>${esc(r.it)}</em> is applied at <code>${esc(r.sc)}</code>, does <em>${esc(r.ct)}</em> inside its definition take its local <code>${esc(r.sc)}</code> meaning (<strong>read-in</strong>) or its <code>${esc(r.isc)}</code> meaning (<strong>lexical</strong>)?
      </div>
      <div class="detail-actions">
        <div class="theorem-pill"><span>${esc(r.thm)}</span><button type="button" class="copy-btn" data-copy="${esc(r.thm)}">Copy theorem</button></div>
        <a class="btn-link" href="${esc(r.url)}" target="_blank" rel="noopener">Open ${esc(r.cid)} on legislation.gov.au &#8599;</a>
      </div>`;
  }

  function renderTable() {
    const isHaz = state.tab === "hazards";
    const cols = isHaz
      ? [
          { key: "act", label: "Instrument" },
          { key: "sc", label: "Local Scope" },
          { key: "it", label: "Outer Term" },
          { key: "ct", label: "Redefined Term" },
          { key: "cq", label: "Local Form" }
        ]
      : [
          { key: "act", label: "In-Force Law & Provision" },
          { key: "k", label: "Defect Kind" },
          { key: "raw", label: "Verbatim Citation / Match" },
          { key: "ev", label: "Diagnostic Evidence" }
        ];

    const thead = document.getElementById("table-head");
    thead.innerHTML =
      "<tr>" +
      cols
        .map((c) => {
          const arrow = state.sortKey === c.key ? (state.sortDir === 1 ? " ▲" : " ▼") : "";
          return `<th data-sort="${c.key}">${esc(c.label)}${arrow}</th>`;
        })
        .join("") +
      "</tr>";
    thead.querySelectorAll("[data-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        if (state.sortKey === th.dataset.sort) {
          state.sortDir *= -1;
        } else {
          state.sortKey = th.dataset.sort;
          state.sortDir = 1;
        }
        state.page = 1;
        renderTable();
      });
    });

    const sorted = [...state.filtered].sort((a, b) => {
      const av = String(a[state.sortKey] || "").toLowerCase();
      const bv = String(b[state.sortKey] || "").toLowerCase();
      return av < bv ? -state.sortDir : av > bv ? state.sortDir : 0;
    });

    const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
    const start = (state.page - 1) * PAGE_SIZE;
    const slice = sorted.slice(start, start + PAGE_SIZE);

    const tbody = document.getElementById("table-body");
    if (!slice.length) {
      tbody.innerHTML = `<tr><td class="empty-state" colspan="${cols.length}">No matching records for the current filters.</td></tr>`;
    } else {
      const qTerm = state.query.trim();
      const html = [];
      for (const r of slice) {
        const exp = state.expandedId === r.id;
        if (isHaz) {
          const meta = KIND_META[r.cq] || { label: r.cq, badge: "badge-navy" };
          html.push(`
            <tr class="summary-row ${exp ? "expanded" : ""}" data-id="${esc(r.id)}" tabindex="0">
              <td><span class="cell-law">${highlight(r.act, qTerm)}</span><span class="cell-sub mono">${esc(r.sid)} · ${r.li ? "LI" : "Act"} · ${esc(r.ctx)}</span></td>
              <td class="mono">${highlight(r.sc, qTerm)}</td>
              <td><strong>${highlight(r.it, qTerm)}</strong><span class="cell-sub">${esc(r.isc === "/" ? "Whole law" : r.isc)}</span></td>
              <td><strong>${highlight(r.ct, qTerm)}</strong></td>
              <td><span class="badge ${meta.badge}">${esc(meta.label)}</span></td>
            </tr>`);
        } else {
          const meta = KIND_META[r.k] || { label: r.k, badge: "badge-navy" };
          html.push(`
            <tr class="summary-row ${exp ? "expanded" : ""}" data-id="${esc(r.id)}" tabindex="0">
              <td><span class="cell-law">${highlight(r.act, qTerm)}</span><span class="cell-sub">${highlight(r.cit.replace(r.act, "").trim() || r.cit, qTerm)} · <span class="mono">${esc(r.sid)}</span></span></td>
              <td><span class="badge ${meta.badge}">${esc(meta.label)}</span>${r.ctx === "transitional" ? '<span class="cell-sub">transitional</span>' : ""}</td>
              <td>${highlight(r.raw.slice(0, 120), qTerm)}</td>
              <td>${highlight(r.ev.slice(0, 145), qTerm)}</td>
            </tr>`);
        }
        if (exp) {
          html.push(`<tr class="detail-row"><td colspan="${cols.length}">${isHaz ? buildHazardDetail(r) : buildFaultDetail(r)}</td></tr>`);
        }
      }
      tbody.innerHTML = html.join("");

      tbody.querySelectorAll("tr.summary-row").forEach((tr) => {
        const toggle = () => {
          state.expandedId = state.expandedId === tr.dataset.id ? null : tr.dataset.id;
          renderTable();
        };
        tr.addEventListener("click", toggle);
        tr.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            toggle();
          }
        });
      });

      tbody.querySelectorAll("[data-copy]").forEach((btn) => {
        btn.addEventListener("click", async (ev) => {
          ev.stopPropagation();
          try {
            await navigator.clipboard.writeText(btn.dataset.copy);
            btn.textContent = "Copied!";
            setTimeout(() => {
              btn.textContent = "Copy theorem";
            }, 1400);
          } catch {
            btn.textContent = "Select to copy";
          }
        });
      });
    }

    document.getElementById("results-summary").textContent =
      `Showing ${sorted.length ? fmt(start + 1) : 0}–${fmt(Math.min(start + PAGE_SIZE, sorted.length))} of ${fmt(sorted.length)} matching records (click any row to inspect verbatim text & Lean 4 theorem)`;
    document.getElementById("page-info").textContent = `Page ${fmt(state.page)} of ${fmt(totalPages)}`;
    document.getElementById("prev-page").disabled = state.page <= 1;
    document.getElementById("next-page").disabled = state.page >= totalPages;
  }

  async function refreshView() {
    syncHash();
    renderTabs();
    const tbody = document.getElementById("table-body");
    let rows;
    try {
      rows = await getActiveDataset();
    } catch (err) {
      tbody.innerHTML = `<tr><td class="empty-state" colspan="5">Failed to load dataset: ${esc(err.message)}</td></tr>`;
      return;
    }

    renderPills(rows);
    const qLower = state.query.trim().toLowerCase();
    const preSidRows = rows.filter((r) => {
      if (state.inst === "act" && r.li) return false;
      if (state.inst === "li" && !r.li) return false;
      if (state.kind !== "all" && rowKind(r) !== state.kind) return false;
      return rowMatchesQuery(r, qLower);
    });
    renderTopChart(preSidRows);

    state.filtered = state.selectedSid
      ? preSidRows.filter((r) => r.sid === state.selectedSid)
      : preSidRows;

    renderChips();
    renderTable();
  }

  function switchTab(tabId) {
    if (state.tab === tabId) return;
    state.tab = tabId;
    state.kind = "all";
    state.selectedSid = "";
    state.expandedId = null;
    state.page = 1;
    state.sortKey = "act";
    state.sortDir = 1;
    refreshView();
  }

  function exportFilteredCsv() {
    const isHaz = state.tab === "hazards";
    const cols = isHaz
      ? [
          ["hazard_id", "id"],
          ["context", "ctx"],
          ["source_series_id", "sid"],
          ["source_act_title", "act"],
          ["scope_path", "sc"],
          ["inherited_term", "it"],
          ["inherited_scope_path", "isc"],
          ["inherited_definition_citation", "icit"],
          ["changed_term", "ct"],
          ["changed_qualifier", "cq"],
          ["changed_definition_citation", "ccit"],
          ["usage_citation", "ucit"],
          ["lean_theorem", "thm"],
          ["register_url", "url"]
        ]
      : [
          ["fault_id", "id"],
          ["kind", "k"],
          ["context", "ctx"],
          ["source_series_id", "sid"],
          ["source_act_title", "act"],
          ["source_citation", "cit"],
          ["raw_reference_text", "raw"],
          ["target_act_title", "tact"],
          ["target_path", "tpath"],
          ["evidence", "ev"],
          ["lean_theorem", "thm"],
          ["register_url", "url"]
        ];
    const csvCell = (val) => `"${String(val == null ? "" : val).replace(/"/g, '""')}"`;
    const lines = [cols.map(([h]) => h).join(",")];
    for (const r of state.filtered) {
      lines.push(cols.map(([, k]) => csvCell(r[k])).join(","));
    }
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
      searchInput.focus();
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.key === "/" && document.activeElement !== searchInput) {
        ev.preventDefault();
        searchInput.focus();
      } else if (ev.key === "Escape" && document.activeElement === searchInput && state.query) {
        clearBtn.click();
      }
    });

    document.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.inst === state.inst);
      btn.addEventListener("click", () => {
        state.inst = btn.dataset.inst;
        document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        state.page = 1;
        refreshView();
      });
    });

    document.getElementById("transitional-toggle").addEventListener("change", (ev) => {
      state.includeTransitional = ev.target.checked;
      state.page = 1;
      state.expandedId = null;
      refreshView();
    });

    document.getElementById("export-csv-btn").addEventListener("click", exportFilteredCsv);
    document.getElementById("prev-page").addEventListener("click", () => {
      if (state.page > 1) {
        state.page -= 1;
        state.expandedId = null;
        renderTable();
      }
    });
    document.getElementById("next-page").addEventListener("click", () => {
      state.page += 1;
      state.expandedId = null;
      renderTable();
    });

    window.addEventListener("hashchange", () => {
      parseHash();
      searchInput.value = state.query;
      clearBtn.classList.toggle("visible", Boolean(state.query));
      refreshView();
    });

    state.summary = await fetchJson("summary.json");
    renderKpis();
    await refreshView();
  }

  init().catch((err) => {
    document.getElementById("table-body").innerHTML =
      `<tr><td class="empty-state" colspan="5">Initialisation failed: ${esc(err.message)}</td></tr>`;
  });
})();
