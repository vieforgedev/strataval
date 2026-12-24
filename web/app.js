(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  // Default opens directly on a coherent Cloud9 Haven Defense story (0-friction first 10 seconds!)
  const STATE = {
    mode: "self_c9",
    division: "ALL",
    team: "Cloud9",
    compareTeam: "Sentinels",
    map: "haven",
    patch: "ALL",
    comp: "ALL",
    side: "defender",
    phase: "ALL",
    ecoTier: "ALL",
    category: "PLACEABLE",
    agent: "ALL",
    ability: "ALL",
    player: "ALL",
    weapon: "operator",
    activeTab: "utility",
    lens: "utility",
    darkTheme: false,
    cvdSafe: false,
    zoom: 1.0,
    panX: 0,
    panY: 0,
    layers: {
      kde: true,
      rays: true,
      cones: true,
      plants: false,
      ops: false,
      sightlines: false,
      callouts: true,
    },
    highlightedCallout: null,
    activePreset: "c9_haven_def",
    meta: null,
    lastData: null,
  };

  const PRESETS = {
    c9_haven_def: {
      mode: "self_c9", team: "Cloud9", map: "haven", side: "defender",
      category: "PLACEABLE", phase: "ALL", ecoTier: "ALL", tab: "utility", lens: "utility",
    },
    c9_vs_sen: {
      mode: "self_c9", team: "Cloud9", compareTeam: "Sentinels", map: "haven", side: "defender",
      category: "PLACEABLE", phase: "ALL", ecoTier: "ALL", tab: "compare", lens: "utility",
    },
    c9_op_sightlines: {
      mode: "self_c9", team: "Cloud9", map: "haven", side: "ALL",
      category: "PLACEABLE", phase: "ALL", ecoTier: "ALL", weapon: "operator", tab: "operator", lens: "sniper",
    },
    c9gc_haven: {
      mode: "self_c9_gc", team: "Cloud9 GC", map: "ascent", side: "ALL",
      category: "PLACEABLE", phase: "ALL", ecoTier: "ALL", tab: "antistrat", lens: "utility",
    },
    giantx_ascent: {
      mode: "opponent", team: "GIANTX (2)", map: "ascent", side: "attacker",
      category: "PLACEABLE", phase: "ALL", ecoTier: "ALL", tab: "utility", lens: "utility",
    },
    lotus_plants: {
      mode: "opponent", team: "ALL", map: "lotus", side: "ALL",
      category: "PLACEABLE", phase: "ALL", ecoTier: "ALL", tab: "audit", lens: "spike",
    },
  };

  function palette() {
    if (STATE.cvdSafe) {
      return STATE.darkTheme
        ? {
            crimson: "#FB923C", teal: "#60A5FA", amber: "#FACC15",
            smoke: "#38BDF8", cone: "#38BDF8", plant: "#F472B6",
            voidBg: "#0A0F15", floorBg: "#182230", wallStroke: "#4D6582", gridStroke: "#1B2636",
            labelInk: "#9FB2C8", labelPill: "rgba(14,19,25,0.84)",
            pinText: "#FFFFFF",
            heat: [
              "rgba(96, 165, 250, 0.22)",
              "rgba(56, 189, 248, 0.34)",
              "rgba(250, 204, 21, 0.46)",
              "rgba(251, 146, 60, 0.66)",
            ],
          }
        : {
            crimson: "#EA580C", teal: "#2563EB", amber: "#CA8A04",
            smoke: "#0284C7", cone: "#0284C7", plant: "#DB2777",
            voidBg: "#E7E4DC", floorBg: "#FDFCF9", wallStroke: "#5B6B82", gridStroke: "#DAD6CB",
            labelInk: "#3F4756", labelPill: "rgba(253,252,249,0.88)",
            pinText: "#FFFFFF",
            // Monotonic-darkness clipped scale for light cream paper (zero yellow mud!)
            heat: [
              "rgba(37, 99, 235, 0.16)",
              "rgba(29, 78, 216, 0.28)",
              "rgba(234, 88, 12, 0.42)",
              "rgba(194, 65, 12, 0.62)",
            ],
          };
    }
    if (STATE.darkTheme) {
      return {
        crimson: "#FF4655", teal: "#14B8A6", amber: "#F59E0B",
        smoke: "#60A5FA", cone: "#38BDF8", plant: "#C084FC",
        voidBg: "#0A0F15", floorBg: "#182230", wallStroke: "#4D6582", gridStroke: "#1B2636",
        labelInk: "#9FB2C8", labelPill: "rgba(14,19,25,0.84)",
        pinText: "#FFFFFF",
        heat: [
          "rgba(20, 184, 166, 0.16)",
          "rgba(245, 158, 11, 0.30)",
          "rgba(255, 115, 45, 0.44)",
          "rgba(255, 70, 85, 0.64)",
        ],
      };
    }
    // Default: Daylight Tactical Paper (Scientific Monotonic-Darkness Heat Scale)
    return {
      crimson: "#E11D48", teal: "#0F766E", amber: "#D97706",
      smoke: "#0284C7", cone: "#0284C7", plant: "#7C3AED",
      voidBg: "#E7E4DC", floorBg: "#FDFCF9", wallStroke: "#5B6B82", gridStroke: "#DAD6CB",
      labelInk: "#3F4756", labelPill: "rgba(253,252,249,0.88)",
      pinText: "#FFFFFF",
      heat: [
        "rgba(14, 116, 144, 0.16)",
        "rgba(15, 118, 110, 0.28)",
        "rgba(225, 29, 72, 0.42)",
        "rgba(159, 18, 57, 0.62)",
      ],
    };
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function titleSlug(s) {
    return String(s || "").replace(/[-_]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }

  function makeCategoryIcon(cat) {
    const wrap = el("div", `cat-icon cat-${cat}`);
    const svg = svgEl("svg", { viewBox: "0 0 20 20", fill: "none", "aria-hidden": "true" });
    if (cat === "RECON") {
      svg.appendChild(svgEl("path", { d: "M2.5 10C4.3 6.6 7 5 10 5s5.7 1.6 7.5 5c-1.8 3.4-4.5 5-7.5 5s-5.7-1.6-7.5-5Z", stroke: "currentColor", "stroke-width": 1.6 }));
      svg.appendChild(svgEl("circle", { cx: 10, cy: 10, r: 2.3, fill: "currentColor" }));
    } else if (cat === "SMOKE") {
      svg.appendChild(svgEl("path", { d: "M6 14.5h8.2a3.3 3.3 0 0 0 .4-6.5A4.6 4.6 0 0 0 5.7 7a3.6 3.6 0 0 0 .3 7.5Z", stroke: "currentColor", "stroke-width": 1.6 }));
    } else if (cat === "SNIPER") {
      svg.appendChild(svgEl("circle", { cx: 10, cy: 10, r: 5.5, stroke: "currentColor", "stroke-width": 1.6 }));
      svg.appendChild(svgEl("path", { d: "M10 2.5v3M10 14.5v3M2.5 10h3M14.5 10h3", stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round" }));
    } else if (cat === "STALL") {
      svg.appendChild(svgEl("path", { d: "M10.2 3c2.5 2.4 4.3 4.8 4.3 7.6a4.5 4.5 0 1 1-9 0c0-1.6.7-3.1 1.8-4.5.2 1.2 1 2 1.8 2.2-.2-2 .3-3.8 1.1-5.3Z", stroke: "currentColor", "stroke-width": 1.6, "stroke-linejoin": "round" }));
    } else {
      // Sentinel / Placeable Shield
      svg.appendChild(svgEl("path", { d: "M10 3l6 2.5v4.3c0 3.7-2.6 6.4-6 7.4-3.4-1-6-3.7-6-7.4V5.5L10 3Z", stroke: "currentColor", "stroke-width": 1.6, "stroke-linejoin": "round" }));
      svg.appendChild(svgEl("circle", { cx: 10, cy: 9.8, r: 1.8, fill: "currentColor" }));
    }
    wrap.appendChild(svg);
    return wrap;
  }

  function fillSelect(sel, items, allLabel, currentVal, labelFn = (x) => x) {
    clear(sel);
    if (allLabel !== null) {
      const opt = el("option", "", allLabel);
      opt.value = "ALL";
      sel.appendChild(opt);
    }
    for (const it of items) {
      const opt = el("option", "", labelFn(it));
      opt.value = it;
      sel.appendChild(opt);
    }
    if ([...sel.options].some((o) => o.value === currentVal)) {
      sel.value = currentVal;
    } else if (sel.options.length > 0) {
      sel.selectedIndex = 0;
    }
    return sel.value;
  }

  function showTooltip(title, meta, badge = "") {
    const tip = document.getElementById("mapTooltip");
    if (!title) {
      tip.classList.add("hidden");
      return;
    }
    clear(tip);
    tip.appendChild(el("div", "tip-title", title));
    if (meta) tip.appendChild(el("div", "tip-meta", meta));
    if (badge) tip.appendChild(el("span", "tip-badge", badge));
    tip.classList.remove("hidden");
  }

  function setLens(lens, rerender = true) {
    STATE.lens = lens;
    if (lens === "utility") {
      STATE.layers = { kde: true, rays: true, cones: true, plants: false, ops: false, sightlines: false, callouts: true };
    } else if (lens === "sniper") {
      STATE.layers = { kde: false, rays: false, cones: false, plants: false, ops: true, sightlines: true, callouts: true };
    } else if (lens === "spike") {
      STATE.layers = { kde: false, rays: false, cones: false, plants: true, ops: false, sightlines: false, callouts: true };
    }
    syncLayerCheckboxes();
    document.querySelectorAll(".lens-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.lens === lens);
    });
    renderMapLegend();
    if (rerender && STATE.lastData) renderTacticalMap(STATE.lastData);
  }

  function syncLayerCheckboxes() {
    const map = [
      ["toggleKde", "kde"],
      ["toggleRays", "rays"],
      ["toggleCones", "cones"],
      ["togglePlants", "plants"],
      ["toggleOps", "ops"],
      ["toggleSightlines", "sightlines"],
      ["toggleCallouts", "callouts"],
    ];
    for (const [id, key] of map) {
      const box = document.getElementById(id);
      if (box) box.checked = Boolean(STATE.layers[key]);
    }
  }

  function renderMapLegend() {
    const wrap = document.getElementById("mapLegend");
    clear(wrap);
    const items = el("div", "map-legend-items");
    const addItem = (dotCls, label) => {
      const sp = el("span");
      sp.appendChild(el("i", `dot ${dotCls}`));
      sp.appendChild(document.createTextNode(label));
      items.appendChild(sp);
    };
    if (STATE.layers.kde || STATE.layers.rays || STATE.layers.cones || STATE.lens === "utility") {
      addItem("dot-amber", "Recurring Utility");
      if (STATE.layers.cones) addItem("dot-cone", "±18° Throw Cone");
    }
    if (STATE.layers.ops || STATE.layers.sightlines || STATE.lens === "sniper") {
      addItem("dot-crimson", "Aggressive 0–20s");
      addItem("dot-teal", "Anchor 20–40s+");
      if (STATE.layers.sightlines) addItem("dot-sightline", "Kill Sightline");
    }
    if (STATE.layers.plants || STATE.lens === "spike") {
      addItem("dot-plant", "Spike Plant Site");
    }
    wrap.appendChild(items);
    const hint = el("span", "", STATE.highlightedCallout ? `Spotlight: ${STATE.highlightedCallout} (click card to clear)` : "Hover or click any pin for details · Scroll to zoom");
    wrap.appendChild(hint);
  }

  function updateAdvancedChips() {
    const chips = [];
    if (STATE.division !== "ALL") chips.push(["Division", STATE.division, () => { STATE.division = "ALL"; document.getElementById("divisionSelect").value = "ALL"; }]);
    if (STATE.patch !== "ALL") chips.push(["Patch", STATE.patch, () => { STATE.patch = "ALL"; document.getElementById("patchSelect").value = "ALL"; }]);
    if (STATE.comp !== "ALL") chips.push(["Comp", STATE.comp, () => { STATE.comp = "ALL"; document.getElementById("compSelect").value = "ALL"; }]);
    if (STATE.phase !== "ALL") chips.push(["Clock", STATE.phase, () => { STATE.phase = "ALL"; syncSeg("phaseGroup", "ALL"); }]);
    if (STATE.ecoTier !== "ALL") chips.push(["Economy", titleSlug(STATE.ecoTier), () => { STATE.ecoTier = "ALL"; syncSeg("ecoGroup", "ALL"); }]);
    if (STATE.agent !== "ALL") chips.push(["Agent", titleSlug(STATE.agent), () => { STATE.agent = "ALL"; document.getElementById("agentSelect").value = "ALL"; }]);
    if (STATE.player !== "ALL") chips.push(["Player", STATE.player, () => { STATE.player = "ALL"; document.getElementById("playerSelect").value = "ALL"; }]);
    if (STATE.ability !== "ALL") chips.push(["Ability", titleSlug(STATE.ability), () => { STATE.ability = "ALL"; document.getElementById("abilitySelect").value = "ALL"; }]);
    if (STATE.weapon !== "operator") chips.push(["Weapon", titleSlug(STATE.weapon), () => { STATE.weapon = "operator"; syncSeg("weaponGroup", "operator"); }]);

    const cntBadge = document.getElementById("activeFilterCount");
    cntBadge.textContent = String(chips.length);
    cntBadge.classList.toggle("hidden", chips.length === 0);

    const row = document.getElementById("activeChipsRow");
    clear(row);
    row.classList.toggle("hidden", chips.length === 0);
    for (const [label, val, onRemove] of chips) {
      const chip = el("span", "active-chip");
      chip.appendChild(document.createTextNode(`${label}: ${val}`));
      const x = el("button", "chip-x", "×");
      x.type = "button";
      x.setAttribute("aria-label", `Remove ${label} filter`);
      x.addEventListener("click", () => {
        onRemove();
        refreshScout();
      });
      chip.appendChild(x);
      row.appendChild(chip);
    }
  }

  function syncSeg(groupId, val) {
    const g = document.getElementById(groupId);
    if (!g) return;
    g.querySelectorAll("button[data-val]").forEach((b) => {
      b.classList.toggle("active", b.dataset.val === val);
    });
  }

  function syncModeButtons() {
    document.querySelectorAll(".mode-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === STATE.mode);
    });
  }

  function syncMapPills() {
    document.querySelectorAll(".map-pill").forEach((b) => {
      b.classList.toggle("active", b.dataset.map === STATE.map);
    });
    const sel = document.getElementById("mapSelect");
    if (sel) sel.value = STATE.map;
  }

  function switchTab(tabName, autoLens = true) {
    STATE.activeTab = tabName;
    document.querySelectorAll(".intel-tab").forEach((t) => {
      const on = t.dataset.tab === tabName;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", String(on));
    });
    document.querySelectorAll(".intel-pane").forEach((p) => {
      p.classList.toggle("active", p.id === `pane-${tabName}`);
    });
    if (autoLens) {
      if (tabName === "operator") setLens("sniper");
      else if (tabName === "audit") setLens("spike");
      else setLens("utility");
    }
  }

  function applyPreset(presetKey) {
    const pr = PRESETS[presetKey];
    if (!pr) return;
    STATE.activePreset = presetKey;
    STATE.mode = pr.mode;
    STATE.division = "ALL";
    STATE.team = pr.team;
    if (pr.compareTeam) STATE.compareTeam = pr.compareTeam;
    STATE.map = pr.map;
    STATE.patch = "ALL";
    STATE.comp = "ALL";
    STATE.side = pr.side;
    STATE.phase = pr.phase || "ALL";
    STATE.ecoTier = pr.ecoTier || "ALL";
    STATE.category = pr.category || "PLACEABLE";
    STATE.agent = "ALL";
    STATE.ability = "ALL";
    STATE.player = "ALL";
    STATE.weapon = pr.weapon || "operator";
    STATE.highlightedCallout = null;
    STATE.zoom = 1.0;
    STATE.panX = 0;
    STATE.panY = 0;

    document.querySelectorAll(".preset-pill").forEach((b) => {
      b.classList.toggle("active", b.dataset.preset === presetKey);
    });
    syncModeButtons();
    syncMapPills();
    syncSeg("sideGroup", STATE.side);
    syncSeg("phaseGroup", STATE.phase);
    syncSeg("ecoGroup", STATE.ecoTier);
    syncSeg("weaponGroup", STATE.weapon);
    document.getElementById("divisionSelect").value = STATE.division;
    document.getElementById("patchSelect").value = STATE.patch;
    document.getElementById("compSelect").value = STATE.comp;
    document.getElementById("categorySelect").value = STATE.category;
    const teamSel = document.getElementById("teamSelect");
    if ([...teamSel.options].some((o) => o.value === STATE.team)) teamSel.value = STATE.team;
    const cmpSel = document.getElementById("compareTeamSelect");
    if (pr.compareTeam && [...cmpSel.options].some((o) => o.value === pr.compareTeam)) cmpSel.value = pr.compareTeam;

    switchTab(pr.tab, false);
    setLens(pr.lens, false);
    refreshScout();
  }

  function buildQuery() {
    const p = new URLSearchParams({
      mode: STATE.mode,
      division: STATE.division,
      team: STATE.team,
      compare_team: STATE.compareTeam,
      map: STATE.map,
      patch: STATE.patch,
      comp: STATE.comp,
      side: STATE.side,
      phase: STATE.phase,
      eco_tier: STATE.ecoTier,
      category: STATE.category,
      agent: STATE.agent,
      ability: STATE.ability,
      player: STATE.player,
      weapon: STATE.weapon,
    });
    return p.toString();
  }

  async function init() {
    bindEvents();
    const res = await fetch("/api/meta");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const payload = await res.json();
    STATE.meta = payload;
    const opts = payload.options || {};

    const games = Number(payload.meta.valid_games_scanned || 0).toLocaleString("en-US");
    const casts = Number(payload.meta.ability_casts_joined || 0).toLocaleString("en-US");
    document.getElementById("corpusBadge").textContent = `${games} Games · ${casts} Casts`;
    document.getElementById("qualityBadge").textContent = `5Hz/1Hz ok: ${payload.meta.quality_ok_pct ?? "--"}%`;
    document.getElementById("corpusSummaryPill").textContent = `${games} Games · ${casts} Casts`;

    fillSelect(document.getElementById("divisionSelect"), opts.divisions || [], "All Circuits", STATE.division);
    fillSelect(document.getElementById("teamSelect"), opts.teams || [], "All Teams", STATE.team);
    STATE.compareTeam = fillSelect(
      document.getElementById("compareTeamSelect"),
      opts.teams || ["Sentinels"],
      null,
      (opts.teams || []).includes("Sentinels") ? "Sentinels" : (opts.teams || ["Cloud9"])[0],
    );
    fillSelect(document.getElementById("patchSelect"), opts.patches || [], "All Patches", STATE.patch, (p) => `Patch ${p}`);
    fillSelect(document.getElementById("compSelect"), opts.comps || [], "All Comps", STATE.comp);

    const maps = opts.maps || ["haven"];
    STATE.map = fillSelect(
      document.getElementById("mapSelect"),
      maps,
      null,
      maps.includes("haven") ? "haven" : maps[0],
      (m) => titleSlug(m),
    );
    const mapStrip = document.getElementById("mapPillStrip");
    clear(mapStrip);
    for (const m of maps) {
      const btn = el("button", `map-pill${m === STATE.map ? " active" : ""}`, titleSlug(m));
      btn.type = "button";
      btn.dataset.map = m;
      btn.addEventListener("click", () => {
        STATE.map = m;
        STATE.highlightedCallout = null;
        STATE.activePreset = null;
        STATE.zoom = 1.0;
        STATE.panX = 0;
        STATE.panY = 0;
        document.querySelectorAll(".preset-pill").forEach((b) => b.classList.remove("active"));
        syncMapPills();
        refreshScout();
      });
      mapStrip.appendChild(btn);
    }

    syncModeButtons();
    syncSeg("sideGroup", STATE.side);
    setLens("utility", false);
    await refreshScout();
  }

  async function refreshScout() {
    showTooltip("");
    const teamSel = document.getElementById("teamSelect");
    teamSel.disabled = STATE.mode !== "opponent";
    if (STATE.mode === "self_c9") {
      STATE.team = "Cloud9";
      if ([...teamSel.options].some((o) => o.value === "Cloud9")) teamSel.value = "Cloud9";
      if (STATE.compareTeam === "Cloud9") {
        STATE.compareTeam = "Sentinels";
        const cmpSel = document.getElementById("compareTeamSelect");
        if ([...cmpSel.options].some((o) => o.value === "Sentinels")) cmpSel.value = "Sentinels";
      }
    }
    if (STATE.mode === "self_c9_gc") {
      STATE.team = "Cloud9 GC";
      if ([...teamSel.options].some((o) => o.value === "Cloud9 GC")) teamSel.value = "Cloud9 GC";
      if (STATE.compareTeam === "Cloud9 GC") {
        STATE.compareTeam = "Cloud9";
        const cmpSel = document.getElementById("compareTeamSelect");
        if ([...cmpSel.options].some((o) => o.value === "Cloud9")) cmpSel.value = "Cloud9";
      }
    }

    updateAdvancedChips();
    const res = await fetch(`/api/scout?${buildQuery()}`);
    if (!res.ok) return;
    const data = await res.json();
    STATE.lastData = data;

    document.getElementById("latencyBadge").textContent = `${data.latency_ms} ms`;
    const scoped = data.scoped_options || {};
    fillSelect(document.getElementById("agentSelect"), scoped.agents || [], "All Agents", STATE.agent, titleSlug);
    fillSelect(document.getElementById("abilitySelect"), scoped.abilities || [], "All Abilities", STATE.ability, titleSlug);
    fillSelect(document.getElementById("playerSelect"), scoped.players || [], "All Players", STATE.player);

    const mapName = (data.map_geometry && data.map_geometry.display_name) || titleSlug(STATE.map);
    document.getElementById("mapHeadline").textContent = mapName;
    const teamLabel = STATE.team === "ALL" ? "All Pro Teams" : STATE.team;
    const sideLabel = STATE.side === "ALL" ? "Both Sides" : (STATE.side === "defender" ? "Defense" : "Attack");
    const phaseLabel = STATE.phase === "ALL" ? "Full Round" : STATE.phase;
    document.getElementById("mapSubHeadline").textContent = `${teamLabel} · ${sideLabel} · ${phaseLabel}`;

    const leadCluster = (data.utility.clusters || [])[0];
    const pl = data.plants || {};
    const topPlant = (pl.hotspots || [])[0];
    let headline = leadCluster
      ? leadCluster.headline
      : (data.operator.headline || "No matching rounds under current filters — try Reset or widen Side/Patch.");
    if (STATE.lens === "sniper" && data.operator && data.operator.headline) {
      headline = data.operator.headline;
    } else if (STATE.lens === "spike" && pl.attacker_plants > 0) {
      const spotTxt = topPlant ? ` — top plant hotspot at ${topPlant.callout} (${topPlant.win_pct}% win)` : "";
      headline = `${mapName} Spike & Retake Control: ${pl.postplant_win_pct ?? "—"}% Attacker Post-Plant Win (${pl.attacker_plants} plants) vs ${pl.defender_retake_win_pct ?? "—"}% Defender Retake Win${spotTxt}.`;
    }
    document.getElementById("primaryHeadlineBar").textContent = headline;

    renderTacticalMap(data);
    renderMapLegend();
    renderPhaseBars(data.utility);
    renderKpis(data);
    renderUtilityCards(data.utility);
    renderOperatorPane(data.operator);
    renderAntiStratPane(data.anti_strat);
    renderComparePane(data.comparison);
    renderAuditPane(data);
  }

  function heatColor(val, pal) {
    if (val < 0.24) return pal.heat[0];
    if (val < 0.48) return pal.heat[1];
    if (val < 0.72) return pal.heat[2];
    return pal.heat[3];
  }

  function renderTacticalMap(data) {
    const frame = document.getElementById("tacticalMapFrame");
    const oldSvg = frame.querySelector("svg");
    if (oldSvg) oldSvg.remove();

    const pal = palette();
    const geom = data.map_geometry || {};
    const callouts = geom.callouts || [];
    const floorRings = geom.floorplan_rings || [];
    const hullPts = geom.hull || [];
    const bounds = Array.isArray(geom.view_bounds) && geom.view_bounds.length === 4
      ? geom.view_bounds
      : [0.02, 0.02, 0.98, 0.98];

    // Tight architectural fitBounds viewBox (zero dead pillarboxing & 100% above-the-fold!)
    const W = 820;
    const H = 510;
    const bx0 = bounds[0];
    const by0 = bounds[1];
    const bSpan = Math.max(bounds[2] - bounds[0], bounds[3] - bounds[1], 0.35);
    const mapSize = Math.min(W - 60, H - 30);
    const ox = (W - mapSize) / 2;
    const oy = (H - mapSize) / 2;

    const px = (u) => ox + ((Math.max(0, Math.min(1, Number(u))) - bx0) / bSpan) * mapSize;
    const py = (v) => oy + ((Math.max(0, Math.min(1, Number(v))) - by0) / bSpan) * mapSize;

    // Apply zoom & pan via SVG viewBox so every vector stays razor sharp at 200%+!
    const z = Math.max(1.0, Math.min(3.0, STATE.zoom));
    const vw = W / z;
    const vh = H / z;
    const maxPanX = (W - vw) / 2;
    const maxPanY = (H - vh) / 2;
    STATE.panX = Math.max(-maxPanX, Math.min(maxPanX, STATE.panX));
    STATE.panY = Math.max(-maxPanY, Math.min(maxPanY, STATE.panY));
    const vx = (W - vw) / 2 + STATE.panX;
    const vy = (H - vh) / 2 + STATE.panY;

    const svg = svgEl("svg", {
      viewBox: `${vx.toFixed(1)} ${vy.toFixed(1)} ${vw.toFixed(1)} ${vh.toFixed(1)}`,
      role: "img",
      "aria-label": `${geom.display_name || STATE.map} architectural tactical map`,
    });

    const defs = svgEl("defs");
    const addArrow = (id, col) => {
      const m = svgEl("marker", { id, viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" });
      m.appendChild(svgEl("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: col }));
      defs.appendChild(m);
    };
    addArrow("arrowAmber", pal.amber);
    addArrow("arrowTeal", pal.teal);
    addArrow("arrowCrimson", pal.crimson);

    const blur = svgEl("filter", { id: "kdeBlur", x: "-25%", y: "-25%", width: "150%", height: "150%" });
    blur.appendChild(svgEl("feGaussianBlur", { stdDeviation: "13" }));
    defs.appendChild(blur);

    // Subtle soft shadow under architectural floorplan slab
    const floorShadow = svgEl("filter", { id: "floorDrop", x: "-8%", y: "-8%", width: "116%", height: "116%" });
    floorShadow.appendChild(svgEl("feDropShadow", { dx: 0, dy: 3, stdDeviation: 4, "flood-color": "#0f172a", "flood-opacity": STATE.darkTheme ? "0.45" : "0.10" }));
    defs.appendChild(floorShadow);
    svg.appendChild(defs);

    // Layer 0: Subtle Architectural Drafting Grid
    const gGrid = svgEl("g", { id: "layer-cad-grid" });
    gGrid.appendChild(svgEl("rect", { x: -200, y: -200, width: W + 400, height: H + 400, fill: pal.voidBg }));
    const step = 44;
    for (let x = 0; x <= W; x += step) {
      gGrid.appendChild(svgEl("line", { x1: x, y1: 0, x2: x, y2: H, stroke: pal.gridStroke, "stroke-width": 0.8 }));
    }
    for (let y = 0; y <= H; y += step) {
      gGrid.appendChild(svgEl("line", { x1: 0, y1: y, x2: W, y2: y, stroke: pal.gridStroke, "stroke-width": 0.8 }));
    }
    svg.appendChild(gGrid);

    // Layer 1: REAL Data-Derived Architectural Walkable Floorplan (Marching Squares, 0 Riot Art!)
    const gHull = svgEl("g", { id: "layer-hull" });
    if (floorRings.length > 0) {
      const dParts = floorRings.map((ring) =>
        "M " + ring.map(([ru, rv]) => `${px(ru).toFixed(1)} ${py(rv).toFixed(1)}`).join(" L ") + " Z"
      );
      gHull.appendChild(svgEl("path", {
        d: dParts.join(" "),
        fill: pal.floorBg,
        "fill-rule": "evenodd",
        stroke: pal.wallStroke,
        "stroke-width": 1.9,
        "stroke-linejoin": "round",
        filter: "url(#floorDrop)",
      }));
    } else if (hullPts.length >= 3) {
      const hullStr = hullPts.map(([hu, hv]) => `${px(hu).toFixed(1)},${py(hv).toFixed(1)}`).join(" ");
      gHull.appendChild(svgEl("polygon", {
        points: hullStr,
        fill: pal.floorBg, stroke: pal.wallStroke, "stroke-width": 1.8,
      }));
    }
    svg.appendChild(gHull);

    // Layer 2: Smooth Gaussian-Blurred KDE Heatmap (Monotonic Darkness on Light Paper!)
    if (STATE.layers.kde && Array.isArray(data.utility.kde_grid) && data.utility.kde_grid.length > 0) {
      const grid = data.utility.kde_grid;
      const gsz = grid.length;
      const cellPx = (mapSize / bSpan) / gsz;
      const heatG = svgEl("g", { id: "layer-kde", filter: "url(#kdeBlur)", opacity: STATE.darkTheme ? "0.86" : "0.78" });
      for (let r = 0; r < gsz; r += 1) {
        for (let c = 0; c < gsz; c += 1) {
          const val = grid[r][c];
          if (val < 0.16) continue;
          const gu = (c + 0.5) / gsz;
          const gv = (r + 0.5) / gsz;
          heatG.appendChild(svgEl("circle", {
            cx: px(gu), cy: py(gv), r: cellPx * 0.96,
            fill: heatColor(val, pal),
          }));
        }
      }
      svg.appendChild(heatG);
    }

    // Layer 3: Architectural Site Badges (A / B / C) & ATK / DEF Spawn Pills
    const gSites = svgEl("g", { id: "layer-sites" });
    const occupiedLabelBoxes = [];
    for (const c of callouts) {
      if (c.region === "Site" && ["A", "B", "C"].includes(c.super_region)) {
        const sx = px(c.u);
        const sy = py(c.v);
        const col = c.super_region === "A" ? pal.crimson : (c.super_region === "B" ? pal.teal : pal.amber);
        gSites.appendChild(svgEl("rect", {
          x: sx - 28, y: sy - 20, width: 56, height: 40, rx: 9,
          fill: col, "fill-opacity": STATE.darkTheme ? 0.14 : 0.10,
          stroke: col, "stroke-opacity": 0.65, "stroke-width": 1.6, "stroke-dasharray": "4 3",
        }));
        const lbl = svgEl("text", {
          x: sx, y: sy + 5, fill: col,
          "font-family": "Space Grotesk, sans-serif", "font-size": 12.5, "font-weight": 700, "text-anchor": "middle",
        });
        lbl.textContent = `SITE ${c.super_region}`;
        gSites.appendChild(lbl);
        occupiedLabelBoxes.push([sx - 34, sy - 24, sx + 34, sy + 24]);
      }
    }

    const drawSpawnBadge = (pt, text, col) => {
      if (!Array.isArray(pt) || pt.length < 2) return;
      const sx = px(pt[0]);
      const sy = py(pt[1]);
      gSites.appendChild(svgEl("rect", {
        x: sx - 32, y: sy - 10, width: 64, height: 20, rx: 10,
        fill: pal.floorBg, stroke: col, "stroke-width": 1.5,
      }));
      const lbl = svgEl("text", {
        x: sx, y: sy + 3.8, fill: col,
        "font-family": "Space Grotesk, sans-serif", "font-size": 9.5, "font-weight": 700, "text-anchor": "middle",
      });
      lbl.textContent = text;
      gSites.appendChild(lbl);
      occupiedLabelBoxes.push([sx - 36, sy - 14, sx + 36, sy + 14]);
    };
    drawSpawnBadge(geom.atk_spawn, "ATK SPAWN", pal.crimson);
    drawSpawnBadge(geom.def_spawn, "DEF SPAWN", pal.teal);
    svg.appendChild(gSites);

    // Layer 4: Collision-Avoided Area Callout Labels
    if (STATE.layers.callouts) {
      const gCall = svgEl("g", { id: "layer-callouts" });
      for (const c of callouts) {
        if (c.region === "Site" || c.region === "Spawn") continue;
        const cx = px(c.u);
        const cy = py(c.v);
        const txt = c.region || c.label;
        const halfW = Math.max(18, txt.length * 3.1 + 5);
        // Check collision against Site/Spawn boxes and previous labels; try gentle vertical nudge if overlapping
        let ly = cy;
        let placed = false;
        for (const dy of [0, -14, 15, -24, 24]) {
          const candY = cy + dy;
          const hit = occupiedLabelBoxes.some(([x0, y0, x1, y1]) =>
            !(cx + halfW < x0 || cx - halfW > x1 || candY + 7 < y0 || candY - 7 > y1)
          );
          if (!hit) {
            ly = candY;
            placed = true;
            break;
          }
        }
        if (!placed) continue;
        occupiedLabelBoxes.push([cx - halfW, ly - 7, cx + halfW, ly + 7]);

        gCall.appendChild(svgEl("rect", {
          x: cx - halfW, y: ly - 7.5, width: halfW * 2, height: 14, rx: 4,
          fill: pal.labelPill,
        }));
        const lbl = svgEl("text", {
          x: cx, y: ly + 2.8, fill: pal.labelInk,
          "font-family": "Inter, sans-serif", "font-size": 9.5, "font-weight": 600, "text-anchor": "middle",
        });
        lbl.textContent = txt;
        gCall.appendChild(lbl);
      }
      svg.appendChild(gCall);
    }

    const hasSpot = Boolean(STATE.highlightedCallout);

    // Layer 5: Advisory +/-18 deg Throw Uncertainty Cones
    if (STATE.layers.cones) {
      const gCones = svgEl("g", { id: "layer-cones" });
      for (const cl of (data.utility.clusters || []).slice(0, 12)) {
        const cone = cl.uncertainty_cone || [];
        if (cone.length === 3) {
          const isHi = hasSpot && STATE.highlightedCallout === cl.callout;
          const dim = hasSpot && !isHi;
          const pts = cone.map(([cu, cv]) => `${px(cu).toFixed(1)},${py(cv).toFixed(1)}`).join(" ");
          gCones.appendChild(svgEl("polygon", {
            points: pts,
            fill: pal.cone, "fill-opacity": isHi ? 0.28 : 0.16,
            stroke: pal.cone, "stroke-opacity": isHi ? 0.9 : 0.6, "stroke-width": 1.3, "stroke-dasharray": "4 3",
            class: dim ? "sv-dimmed" : "",
          }));
        }
      }
      svg.appendChild(gCones);
    }

    // Layer 6: Spike Plant Hotspots
    if (STATE.layers.plants && data.plants && Array.isArray(data.plants.hotspots)) {
      const gPlants = svgEl("g", { id: "layer-plants" });
      for (const sp of data.plants.hotspots.slice(0, 14)) {
        const sx = px(sp.u);
        const sy = py(sp.v);
        const r = Math.max(8, Math.min(15, 6 + Math.sqrt(sp.plants) * 1.5));
        const tri = svgEl("polygon", {
          points: `${sx},${sy - r} ${sx + r * 0.92},${sy + r * 0.78} ${sx - r * 0.92},${sy + r * 0.78}`,
          fill: pal.plant, "fill-opacity": 0.85, stroke: pal.floorBg, "stroke-width": 1.6,
          class: "sv-pin", tabindex: "0", role: "button",
          "aria-label": `Spike plant at ${sp.callout}, ${sp.win_pct}% win rate`,
        });
        const onShow = () => showTooltip(
          `Spike Plant · ${sp.callout}`,
          `${titleSlug(sp.side)} · ${sp.plants} plants · ${sp.win_pct}% win rate`,
          `Confidence Floor ${sp.wilson_lb_pct}%`,
        );
        tri.addEventListener("mouseenter", onShow);
        tri.addEventListener("focus", onShow);
        tri.addEventListener("mouseleave", () => showTooltip(""));
        tri.addEventListener("blur", () => showTooltip(""));
        gPlants.appendChild(tri);
      }
      svg.appendChild(gPlants);
    }

    // Layer 7: Utility Hotspots + Aim Rays + Focal Dimming
    if (STATE.lens === "utility" || STATE.layers.kde || STATE.layers.rays || STATE.layers.cones) {
      const gUtil = svgEl("g", { id: "layer-utility" });
      const placedNums = [];
      for (const cl of (data.utility.clusters || []).slice(0, 12)) {
        const cx = px(cl.u);
        const cy = py(cl.v);
        const isHi = hasSpot && STATE.highlightedCallout === cl.callout;
        const dim = hasSpot && !isHi;
        const r = Math.max(11, Math.min(23, 8 + Math.sqrt(cl.rounds_with_cast) * 2.1));
        const color = cl.category === "PLACEABLE" ? pal.amber : (cl.category === "RECON" ? pal.teal : pal.smoke);

        if (STATE.layers.rays && cl.aim_samples > 0 && Math.hypot(cl.mean_aim_du, cl.mean_aim_dv) > 0.05) {
          const ex = px(cl.u + cl.mean_aim_du * 0.088);
          const ey = py(cl.v + cl.mean_aim_dv * 0.088);
          gUtil.appendChild(svgEl("line", {
            x1: cx, y1: cy, x2: ex, y2: ey,
            stroke: cl.category === "PLACEABLE" ? pal.amber : pal.teal,
            "stroke-width": isHi ? 3 : 2.1,
            "marker-end": cl.category === "PLACEABLE" ? "url(#arrowAmber)" : "url(#arrowTeal)",
            opacity: dim ? 0.18 : 0.94,
          }));
        }

        if (isHi) {
          gUtil.appendChild(svgEl("circle", {
            cx, cy, r: r + 8, fill: "none", stroke: color, "stroke-width": 2.2, "stroke-dasharray": "4 3", opacity: 0.9,
          }));
        }

        const circ = svgEl("circle", {
          cx, cy, r: isHi ? r + 3 : r,
          fill: color, "fill-opacity": isHi ? 0.92 : 0.80,
          stroke: pal.floorBg, "stroke-width": isHi ? 2.8 : 2,
          class: dim ? "sv-pin sv-dimmed" : "sv-pin",
          tabindex: "0", role: "button",
          "aria-label": `${cl.ability_name} at ${cl.callout}, ${cl.rate_pct}% of rounds`,
        });

        const liftStr = cl.win_lift_pct !== null && cl.win_lift_pct !== undefined
          ? `${cl.win_lift_pct >= 0 ? "+" : ""}${cl.win_lift_pct}% Win Boost`
          : "";
        const styleStr = cl.cast_style && cl.cast_style !== "Unclassified" ? cl.cast_style : "";
        const onShow = () => showTooltip(
          `${cl.ability_name} @ ${cl.callout}`,
          `${cl.team} · ${titleSlug(cl.agent)} · ${cl.rounds_with_cast}/${cl.total_rounds} rounds (${cl.rate_pct}%) · ${cl.phase}`,
          [styleStr, liftStr].filter(Boolean).join(" · ") || `Confidence ${cl.wilson_lb_pct}%`,
        );
        circ.addEventListener("mouseenter", onShow);
        circ.addEventListener("focus", onShow);
        circ.addEventListener("mouseleave", () => showTooltip(""));
        circ.addEventListener("blur", () => showTooltip(""));
        circ.addEventListener("click", () => {
          STATE.highlightedCallout = STATE.highlightedCallout === cl.callout ? null : cl.callout;
          renderTacticalMap(data);
          renderMapLegend();
          renderUtilityCards(data.utility);
        });
        gUtil.appendChild(circ);

        const collides = placedNums.some(([lx, ly]) => Math.hypot(lx - cx, ly - cy) < 24);
        if ((!collides && !dim) || isHi) {
          placedNums.push([cx, cy]);
          const pctLbl = svgEl("text", {
            x: cx, y: cy + 3.5, fill: pal.pinText,
            "font-family": "JetBrains Mono, monospace", "font-size": 9.5, "font-weight": 700,
            "text-anchor": "middle", "pointer-events": "none",
          });
          pctLbl.textContent = `${Math.round(cl.rate_pct)}%`;
          gUtil.appendChild(pctLbl);
        }
      }
      svg.appendChild(gUtil);
    }

    // Layer 8: Operator / Odin Sniper Kill Sightlines (Shooter -> Victim vectors)
    if (STATE.layers.sightlines && Array.isArray(data.operator.sightlines)) {
      const gSl = svgEl("g", { id: "layer-sightlines" });
      for (const sl of data.operator.sightlines.slice(0, 30)) {
        const x1 = px(sl.au);
        const y1 = py(sl.av);
        const x2 = px(sl.tu);
        const y2 = py(sl.tv);
        const aggro = sl.phase === "0-20s";
        const col = aggro ? pal.crimson : pal.teal;
        const line = svgEl("line", {
          x1, y1, x2, y2,
          stroke: col, "stroke-width": Math.min(3.0, 1.6 + sl.w * 0.35),
          "stroke-dasharray": aggro ? "6 3" : "3 3", "stroke-opacity": 0.85,
          class: "sv-pin", tabindex: "0", role: "button",
          "aria-label": `${sl.player} sniper kill from ${sl.callout} to ${sl.target_callout}`,
        });
        const onShow = () => showTooltip(
          `${titleSlug(sl.weapon)} Sightline · ${sl.player}`,
          `${titleSlug(sl.agent)}: ${sl.callout} → ${sl.target_callout} (${sl.w} kill${sl.w > 1 ? "s" : ""})`,
          aggro ? "Early Aggression (0–20s)" : `Anchor Angle (${sl.phase})`,
        );
        line.addEventListener("mouseenter", onShow);
        line.addEventListener("focus", onShow);
        line.addEventListener("mouseleave", () => showTooltip(""));
        line.addEventListener("blur", () => showTooltip(""));
        gSl.appendChild(line);

        const mSz = 4;
        gSl.appendChild(svgEl("line", { x1: x2 - mSz, y1: y2 - mSz, x2: x2 + mSz, y2: y2 + mSz, stroke: col, "stroke-width": 1.8, "pointer-events": "none" }));
        gSl.appendChild(svgEl("line", { x1: x2 - mSz, y1: y2 + mSz, x2: x2 + mSz, y2: y2 - mSz, stroke: col, "stroke-width": 1.8, "pointer-events": "none" }));
      }
      svg.appendChild(gSl);
    }

    // Layer 9: Sniper Angle Origin Pins
    if (STATE.layers.ops) {
      const gOps = svgEl("g", { id: "layer-ops" });
      for (const ap of (data.operator.angle_points || []).slice(0, 35)) {
        const ax = px(ap.u);
        const ay = py(ap.v);
        const aggro = ap.phase === "0-20s";
        const sz = Math.max(7, Math.min(12, 6 + ap.w));
        const pin = aggro
          ? svgEl("rect", { x: ax - sz / 2, y: ay - sz / 2, width: sz, height: sz, rx: 2, fill: pal.crimson, stroke: pal.floorBg, "stroke-width": 1.6, class: "sv-pin", tabindex: "0", role: "button" })
          : svgEl("polygon", { points: `${ax},${ay - sz * 0.85} ${ax + sz * 0.85},${ay} ${ax},${ay + sz * 0.85} ${ax - sz * 0.85},${ay}`, fill: pal.teal, stroke: pal.floorBg, "stroke-width": 1.6, class: "sv-pin", tabindex: "0", role: "button" });
        const onShow = () => showTooltip(
          `${titleSlug(ap.weapon)} Angle · ${ap.player}`,
          `${titleSlug(ap.agent)} holding ${ap.callout} (${ap.w} duels)`,
          aggro ? "Early Duel (0–20s)" : `Anchor Hold (${ap.phase})`,
        );
        pin.addEventListener("mouseenter", onShow);
        pin.addEventListener("focus", onShow);
        pin.addEventListener("mouseleave", () => showTooltip(""));
        pin.addEventListener("blur", () => showTooltip(""));
        gOps.appendChild(pin);
      }
      svg.appendChild(gOps);
    }

    frame.insertBefore(svg, frame.firstChild);
  }

  function renderPhaseBars(util) {
    const pal = palette();
    const wrap = document.getElementById("phaseBars");
    clear(wrap);
    const pt = util.phase_totals || { "0-20s": 0, "20-40s": 0, "40s+": 0 };
    const total = Object.values(pt).reduce((a, b) => a + b, 0);
    document.getElementById("phaseTotalMeta").textContent = `${total.toLocaleString("en-US")} casts`;

    const defs = [
      ["0-20s", "Early Setup (0–20s)", pal.crimson],
      ["20-40s", "Mid-Round (20–40s)", pal.teal],
      ["40s+", "Late Exec (40s+)", pal.amber],
    ];
    for (const [val, label, fillCol] of defs) {
      const cnt = Number(pt[val] || 0);
      const pct = total > 0 ? Math.round((100 * cnt) / total) : 0;
      const btn = el("button", `clock-phase-btn${STATE.phase === val ? " active" : ""}`);
      btn.type = "button";
      const top = el("div", "clock-phase-top");
      top.appendChild(el("span", "clock-phase-name", label));
      top.appendChild(el("span", "clock-phase-pct", `${pct}%`));
      btn.appendChild(top);

      const tr = el("div", "pbar-track");
      const barSvg = svgEl("svg", { viewBox: "0 0 100 8", preserveAspectRatio: "none", class: "sv-bar-svg" });
      if (pct > 0) barSvg.appendChild(svgEl("rect", { x: 0, y: 0, width: pct, height: 8, fill: fillCol, rx: 3 }));
      tr.appendChild(barSvg);
      btn.appendChild(tr);
      btn.appendChild(el("span", "clock-phase-sub", `${cnt.toLocaleString("en-US")} casts`));

      btn.addEventListener("click", () => {
        STATE.phase = STATE.phase === val ? "ALL" : val;
        syncSeg("phaseGroup", STATE.phase);
        refreshScout();
      });
      wrap.appendChild(btn);
    }
  }

  function renderKpis(data) {
    const row = document.getElementById("kpiRow");
    clear(row);
    const lead = (data.utility.clusters || [])[0];
    const op = data.operator || {};
    const pred = data.predictability || {};
    const plants = data.plants || {};

    const liftTxt = lead && lead.win_lift_pct !== null && lead.win_lift_pct !== undefined
      ? `${lead.win_lift_pct >= 0 ? "+" : ""}${lead.win_lift_pct}% win boost`
      : "Verified pattern";

    let predLabel = "No sample";
    let predTone = "";
    if (pred.tier === "BALANCED") { predLabel = "Balanced Variety"; }
    else if (pred.tier === "MODERATE") { predLabel = "Moderate Pattern"; predTone = "tone-warn"; }
    else if (pred.tier === "CRITICAL") { predLabel = "Telegraphed Setup"; predTone = "tone-crit"; }

    const boxes = [
      [
        "Top Setup Confidence",
        lead ? `${lead.wilson_lb_pct}%` : "—",
        lead ? `${lead.rounds_with_cast}/${lead.total_rounds} rnds · ${liftTxt}` : "Widen filters",
        lead && lead.win_lift_pct < 0 ? "tone-crit" : "",
      ],
      [
        "Predictability",
        pred.score !== null && pred.score !== undefined ? `${pred.score}/100` : "—",
        predLabel,
        predTone,
      ],
      [
        "Sniper & Site Control",
        op.buy_rate_pct !== null && op.buy_rate_pct !== undefined ? `${op.buy_rate_pct}% Op` : (plants.postplant_win_pct !== null ? `${plants.postplant_win_pct}% Plant` : "—"),
        plants.defender_retake_win_pct !== null && plants.defender_retake_win_pct !== undefined
          ? `Retake ${plants.defender_retake_win_pct}% · Glass ${op.glass_cannon_pct ?? "—"}%`
          : `Glass Cannon ${op.glass_cannon_pct ?? "—"}%`,
        "",
      ],
    ];

    for (const [lbl, val, sub, tone] of boxes) {
      const b = el("div", "kpi-box");
      b.appendChild(el("span", "kpi-label", lbl));
      b.appendChild(el("span", "kpi-val", val));
      b.appendChild(el("span", `kpi-sub ${tone}`.trim(), sub));
      row.appendChild(b);
    }
  }

  function renderUtilityCards(util) {
    const wrap = document.getElementById("utilityCards");
    clear(wrap);
    const list = util.clusters || [];
    if (list.length === 0) {
      const empty = el("div", "friendly-empty");
      empty.appendChild(el("div", "", "No recurring utility setups matched this narrow slice."));
      const btn = el("button", "sv-pill-btn sm", "Widen to All Utility Classes");
      btn.type = "button";
      btn.addEventListener("click", () => {
        STATE.category = "ALL";
        STATE.phase = "ALL";
        document.getElementById("categorySelect").value = "ALL";
        syncSeg("phaseGroup", "ALL");
        refreshScout();
      });
      empty.appendChild(btn);
      wrap.appendChild(empty);
      return;
    }

    for (const cl of list) {
      const isSel = STATE.highlightedCallout === cl.callout;
      const card = el("div", `intel-card${isSel ? " is-selected" : ""}`);
      const head = el("div", "card-head-row");
      head.appendChild(makeCategoryIcon(cl.category));

      const copy = el("div", "card-head-copy");
      copy.appendChild(el("div", "card-title", `${cl.ability_name} at ${cl.callout}`));
      const who = cl.players && cl.players.length ? ` · ${cl.players.join(", ")}` : "";
      copy.appendChild(el("div", "card-body", `${cl.team} · ${titleSlug(cl.agent)}${who} · ${cl.phase}`));
      head.appendChild(copy);

      const st = el("div", "card-stat-right");
      st.appendChild(el("div", "stat-big", `${Math.round(cl.rate_pct)}%`));
      st.appendChild(el("div", "stat-small", `${cl.rounds_with_cast}/${cl.total_rounds} rnds`));
      head.appendChild(st);
      card.appendChild(head);

      const badges = el("div", "card-badges");
      const sideCls = cl.side === "defender" ? "side-def" : "side-atk";
      badges.appendChild(el("span", `badge-pill ${sideCls}`, cl.side === "defender" ? "Defense" : "Attack"));
      if (cl.win_lift_pct !== null && cl.win_lift_pct !== undefined) {
        const cls = cl.win_lift_pct >= 0 ? "lift-pos" : "lift-neg";
        const sign = cl.win_lift_pct >= 0 ? "+" : "";
        badges.appendChild(el("span", `badge-pill ${cls}`, `${sign}${cl.win_lift_pct}% Win Boost`));
      }
      if (cl.cast_style && cl.cast_style !== "Unclassified") {
        const styleCls = cl.cast_style === "Reactive" ? "style-react" : "style-set";
        const niceStyle = cl.cast_style === "Set Lineup"
          ? `Stationary Lineup${cl.set_lineup_pct !== null ? ` ${Math.round(cl.set_lineup_pct)}%` : ""}`
          : cl.cast_style;
        badges.appendChild(el("span", `badge-pill ${styleCls}`, niceStyle));
      }
      badges.appendChild(el("span", "badge-pill", `Floor ${cl.wilson_lb_pct}%`));
      card.appendChild(badges);

      card.addEventListener("click", () => {
        STATE.highlightedCallout = STATE.highlightedCallout === cl.callout ? null : cl.callout;
        if (STATE.lastData) {
          renderTacticalMap(STATE.lastData);
          renderMapLegend();
          renderUtilityCards(STATE.lastData.utility);
        }
      });
      wrap.appendChild(card);
    }
  }

  function renderOperatorPane(op) {
    const pal = palette();
    const sum = document.getElementById("operatorSummaryBox");
    clear(sum);
    sum.appendChild(el("div", "card-title", op.headline));
    const gcPct = op.glass_cannon_pct ?? 0;
    const meter = el("div", "op-meter");
    const mSvg = svgEl("svg", { viewBox: "0 0 100 9", preserveAspectRatio: "none", class: "sv-bar-svg" });
    if (gcPct > 0) mSvg.appendChild(svgEl("rect", { x: 0, y: 0, width: gcPct, height: 9, fill: pal.crimson }));
    if (100 - gcPct > 0) mSvg.appendChild(svgEl("rect", { x: gcPct, y: 0, width: Math.max(0, 100 - gcPct), height: 9, fill: pal.teal }));
    meter.appendChild(mSvg);
    sum.appendChild(meter);
    sum.appendChild(el("div", "card-body", `Glass Cannon: ${op.glass_cannon_rounds} rnds (${op.glass_cannon_pct ?? "—"}%) · Full Buy: ${op.full_buy_rounds} rnds · Early 0–20s: ${op.aggressive_0_20s_pct ?? "—"}%`));

    const plWrap = document.getElementById("operatorPlayers");
    clear(plWrap);
    for (const tp of (op.top_players || [])) {
      const card = el("div", "intel-card");
      const head = el("div", "card-head-row");
      head.appendChild(makeCategoryIcon("SNIPER"));
      const copy = el("div", "card-head-copy");
      copy.appendChild(el("div", "card-title", `${tp.player} (${titleSlug(tp.agent)})`));
      copy.appendChild(el("div", "card-body", `${tp.team} · Early 0–20s: ${tp.early_pct ?? "—"}% · Glass Cannon: ${tp.glass_pct ?? "—"}% · Opening Duels: ${tp.first_kills}K/${tp.first_deaths}D`));
      head.appendChild(copy);
      const st = el("div", "card-stat-right");
      st.appendChild(el("div", "stat-big", `${tp.kills} K`));
      st.appendChild(el("div", "stat-small", `${tp.weapon_rounds} rnds`));
      head.appendChild(st);
      card.appendChild(head);
      plWrap.appendChild(card);
    }
    if (!(op.top_players || []).length) {
      const empty = el("div", "friendly-empty");
      empty.appendChild(el("div", "", "No sniper rounds recorded for this narrow side/patch slice."));
      const btn = el("button", "sv-pill-btn sm", "View Both Sides");
      btn.type = "button";
      btn.addEventListener("click", () => {
        STATE.side = "ALL";
        syncSeg("sideGroup", "ALL");
        refreshScout();
      });
      empty.appendChild(btn);
      plWrap.appendChild(empty);
    }

    // Actionable empty-state handling: hide empty transfer tables cleanly and offer 1-click widen button!
    const transfers = op.top_transfers || [];
    const agentTransfers = op.agent_transfers || [];
    const trBox = document.getElementById("operatorTransfersWrap");
    const agBox = document.getElementById("operatorAgentTransfersWrap");
    const emptyHint = document.getElementById("operatorEmptyTransferHint");

    trBox.classList.toggle("hidden", transfers.length === 0);
    agBox.classList.toggle("hidden", agentTransfers.length === 0);

    const trWrap = document.getElementById("operatorTransfers");
    clear(trWrap);
    for (const tr of transfers) {
      const r = el("div", "transfer-row");
      const fAg = tr.from_agent ? ` (${titleSlug(tr.from_agent)})` : "";
      const tAg = tr.to_agent ? ` (${titleSlug(tr.to_agent)})` : "";
      r.appendChild(el("span", "", `${tr.from}${fAg} → ${tr.to}${tAg}`));
      r.appendChild(el("span", "badge-pill", `${tr.count}×`));
      trWrap.appendChild(r);
    }

    const agTrWrap = document.getElementById("operatorAgentTransfers");
    clear(agTrWrap);
    for (const atr of agentTransfers) {
      const r = el("div", "transfer-row");
      r.appendChild(el("span", "", `${titleSlug(atr.from_agent)} → ${titleSlug(atr.to_agent)}`));
      r.appendChild(el("span", "badge-pill", `${atr.count}×`));
      agTrWrap.appendChild(r);
    }

    clear(emptyHint);
    if (transfers.length === 0 && agentTransfers.length === 0) {
      emptyHint.classList.remove("hidden");
      emptyHint.appendChild(el("div", "", "No round-to-round sniper handoffs detected in this single-team slice."));
      const btn = el("button", "sv-pill-btn sm", "Inspect League-Wide Weapon Shifts");
      btn.type = "button";
      btn.addEventListener("click", () => {
        STATE.mode = "opponent";
        STATE.team = "ALL";
        STATE.side = "ALL";
        syncModeButtons();
        syncSeg("sideGroup", "ALL");
        document.getElementById("teamSelect").value = "ALL";
        refreshScout();
      });
      emptyHint.appendChild(btn);
    } else {
      emptyHint.classList.add("hidden");
    }
  }

  function renderAntiStratPane(anti) {
    const tBox = document.getElementById("timeoutChecklistBox");
    clear(tBox);
    tBox.appendChild(el("div", "timeout-head", "15-Second Stage Timeout Call"));
    for (const bullet of (anti.timeout_checklist || [])) {
      tBox.appendChild(el("div", "timeout-item", bullet));
    }

    const cap = document.getElementById("antiStratCaption");
    cap.textContent = anti.mode.startsWith("self")
      ? `Self-scouting habits that opponents can read and punish against ${anti.target_team}.`
      : `Counter-utility game plan for Cloud9 vs ${anti.target_team === "ALL" ? "Pro Field" : anti.target_team}.`;

    const wrap = document.getElementById("antiStratCards");
    clear(wrap);
    for (const rec of (anti.recommendations || [])) {
      const card = el("div", `intel-card risk-${rec.risk}`);
      const badges = el("div", "card-badges");
      badges.appendChild(el("span", `badge-pill ${rec.risk === "HIGH" ? "side-atk" : "side-def"}`, `${rec.risk} Priority`));
      badges.appendChild(el("span", "badge-pill", rec.phase));
      badges.appendChild(el("span", "badge-pill", `Counter: ${rec.counter_agents}`));
      card.appendChild(badges);
      card.appendChild(el("div", "card-title", `${rec.ability} at ${rec.callout}`));
      card.appendChild(el("div", "card-body", `${rec.evidence} — ${rec.prescription}`));
      card.addEventListener("click", () => {
        STATE.highlightedCallout = STATE.highlightedCallout === rec.callout ? null : rec.callout;
        if (STATE.lastData) {
          renderTacticalMap(STATE.lastData);
          renderMapLegend();
        }
      });
      wrap.appendChild(card);
    }
    document.getElementById("briefingHash").textContent = `Briefing Verification SHA-256: ${anti.sha256 || "--"}`;
  }

  function renderComparePane(cmp) {
    const pal = palette();
    const sum = document.getElementById("compareSummaryBox");
    clear(sum);
    if (!cmp) return;
    sum.appendChild(el("div", "card-title", `${cmp.team_a} vs ${cmp.team_b}`));
    sum.appendChild(el("div", "card-body", cmp.summary));

    const grid = el("div", "jsd-grid");
    const metrics = [
      [cmp.callout_jsd.toFixed(2), "Location Divergence (JSD)"],
      [cmp.phase_jsd.toFixed(2), "Timing Divergence (JSD)"],
      [cmp.predictability_a && cmp.predictability_a.score !== null ? `${cmp.predictability_a.score}/100` : "—", `${cmp.team_a} Predictability`],
      [cmp.predictability_b && cmp.predictability_b.score !== null ? `${cmp.predictability_b.score}/100` : "—", `${cmp.team_b} Predictability`],
    ];
    for (const [val, lbl] of metrics) {
      const m = el("div", "jsd-metric");
      m.appendChild(el("strong", "", val));
      m.appendChild(el("span", "", lbl));
      grid.appendChild(m);
    }
    sum.appendChild(grid);

    const list = document.getElementById("compareDivergenceList");
    clear(list);
    for (const d of (cmp.top_divergences || [])) {
      const card = el("div", "intel-card");
      const top = el("div", "card-head-row");
      const copy = el("div", "card-head-copy");
      copy.appendChild(el("div", "card-title", d.callout));
      copy.appendChild(el("div", "card-body", `${cmp.team_a}: ${d.team_a_pct}% vs ${cmp.team_b}: ${d.team_b_pct}%`));
      top.appendChild(copy);
      const sign = d.delta_pct >= 0 ? "+" : "";
      top.appendChild(el("span", `badge-pill ${d.delta_pct >= 0 ? "lift-pos" : "lift-neg"}`, `${sign}${d.delta_pct}% gap`));
      card.appendChild(top);

      const barSvg = svgEl("svg", { viewBox: "0 0 100 10", preserveAspectRatio: "none", class: "sv-bar-svg" });
      barSvg.appendChild(svgEl("rect", { x: 0, y: 1, width: Math.min(100, d.team_a_pct), height: 4, rx: 2, fill: pal.teal }));
      barSvg.appendChild(svgEl("rect", { x: 0, y: 6, width: Math.min(100, d.team_b_pct), height: 4, rx: 2, fill: pal.crimson }));
      card.appendChild(barSvg);
      card.addEventListener("click", () => {
        STATE.highlightedCallout = STATE.highlightedCallout === d.callout ? null : d.callout;
        if (STATE.lastData) {
          renderTacticalMap(STATE.lastData);
          renderMapLegend();
        }
      });
      list.appendChild(card);
    }
    if (!(cmp.top_divergences || []).length) {
      list.appendChild(el("div", "friendly-empty", "No overlapping utility records to compare on this map/side."));
    }
  }

  function renderAuditPane(data) {
    const box = document.getElementById("auditDetails");
    clear(box);
    const meta = (STATE.meta && STATE.meta.meta) || {};
    const plants = data.plants || {};
    const rows = [
      ["Full GRID Corpus Integrity", `${meta.valid_games_scanned || 0} finished games from ${meta.series_scanned || 0} valid series (rolled-back & invalid feeds quarantined).`],
      ["3D Supplement Join", `${Number(meta.ability_casts_joined || 0).toLocaleString("en-US")} casts joined via grid_event_id (${meta.quality_ok_pct ?? "--"}% quality=ok; ${Number(meta.in_grid_false_skipped || 0).toLocaleString("en-US")} between-round in_grid=false casts filtered).`],
      ["Team ID Unification", `${meta.team_aliases_merged || 0} historical team aliases merged strictly by GRID team_id via meta/teams.csv (e.g., Blue Otter GC → SEN Otters; duplicate Shopify Rebellion Gold IDs separated by season).`],
      ["Architectural Floorplan Source", "Walkable map silhouettes generated mathematically via 104×104 Marching Squares contours on 827,789 real GRID coordinates (zero Riot imagery)."],
      ["Post-Plant & Retake Split", `Attacker Post-Plant Win: ${plants.postplant_win_pct ?? "—"}% (${plants.attacker_plants || 0} plants) · Defender Retake Win: ${plants.defender_retake_win_pct ?? "—"}% (${plants.defender_retake_attempts || 0} attempts).`],
      ["Coordinate Projection", "Cross-axis mapping u = game_y*xM + xS, v = game_x*yM + yS + ±18° throw cones verified across all 13 maps."],
    ];
    for (const [k, v] of rows) {
      const r = el("div", "audit-row");
      r.appendChild(el("strong", "", k));
      r.appendChild(el("span", "", v));
      box.appendChild(r);
    }

    const pList = document.getElementById("plantHotspotsList");
    clear(pList);
    for (const sp of (plants.hotspots || []).slice(0, 8)) {
      const card = el("div", "intel-card");
      const head = el("div", "card-head-row");
      const copy = el("div", "card-head-copy");
      copy.appendChild(el("div", "card-title", sp.callout));
      copy.appendChild(el("div", "card-body", `${titleSlug(sp.side)} · ${sp.plants} plants · Confidence floor ${sp.wilson_lb_pct}%`));
      head.appendChild(copy);
      const st = el("div", "card-stat-right");
      st.appendChild(el("div", "stat-big", `${sp.win_pct}%`));
      st.appendChild(el("div", "stat-small", "win rate"));
      head.appendChild(st);
      card.appendChild(head);
      pList.appendChild(card);
    }
    if (!(plants.hotspots || []).length) {
      pList.appendChild(el("div", "friendly-empty", "No spike plant records match active map/side/patch filters."));
    }
  }

  function setDrawerOpen(open) {
    const drawer = document.getElementById("advancedFiltersDrawer");
    const backdrop = document.getElementById("drawerBackdrop");
    const btn = document.getElementById("openFiltersBtn");
    drawer.classList.toggle("hidden", !open);
    backdrop.classList.toggle("hidden", !open);
    drawer.setAttribute("aria-hidden", String(!open));
    btn.setAttribute("aria-expanded", String(open));
  }

  function resetAllFilters() {
    STATE.division = "ALL";
    STATE.patch = "ALL";
    STATE.comp = "ALL";
    STATE.side = "ALL";
    STATE.phase = "ALL";
    STATE.ecoTier = "ALL";
    STATE.category = "PLACEABLE";
    STATE.agent = "ALL";
    STATE.ability = "ALL";
    STATE.player = "ALL";
    STATE.weapon = "operator";
    STATE.highlightedCallout = null;
    STATE.activePreset = null;
    STATE.zoom = 1.0;
    STATE.panX = 0;
    STATE.panY = 0;
    if (STATE.mode === "opponent") {
      STATE.team = "ALL";
      document.getElementById("teamSelect").value = "ALL";
    }
    document.querySelectorAll(".preset-pill").forEach((b) => b.classList.remove("active"));
    document.getElementById("divisionSelect").value = "ALL";
    document.getElementById("patchSelect").value = "ALL";
    document.getElementById("compSelect").value = "ALL";
    document.getElementById("categorySelect").value = "PLACEABLE";
    syncSeg("sideGroup", "ALL");
    syncSeg("phaseGroup", "ALL");
    syncSeg("ecoGroup", "ALL");
    syncSeg("weaponGroup", "operator");
    refreshScout();
  }

  function bindSeg(groupId, stateKey) {
    const group = document.getElementById(groupId);
    group.addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-val]");
      if (!btn) return;
      STATE[stateKey] = btn.dataset.val;
      STATE.activePreset = null;
      document.querySelectorAll(".preset-pill").forEach((b) => b.classList.remove("active"));
      syncSeg(groupId, STATE[stateKey]);
      refreshScout();
    });
  }

  function bindEvents() {
    // 1-Click Story Presets
    document.getElementById("presetStrip").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-preset]");
      if (!btn) return;
      applyPreset(btn.dataset.preset);
    });

    // Mode Switch
    document.querySelectorAll(".mode-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.mode = btn.dataset.mode;
        STATE.player = "ALL";
        STATE.agent = "ALL";
        STATE.ability = "ALL";
        STATE.highlightedCallout = null;
        STATE.activePreset = null;
        document.querySelectorAll(".preset-pill").forEach((b) => b.classList.remove("active"));
        syncModeButtons();
        if (STATE.mode.startsWith("self")) {
          switchTab("antistrat");
        }
        refreshScout();
      });
    });

    // Selects
    for (const [id, key] of [
      ["divisionSelect", "division"],
      ["teamSelect", "team"],
      ["compareTeamSelect", "compareTeam"],
      ["mapSelect", "map"],
      ["patchSelect", "patch"],
      ["compSelect", "comp"],
      ["categorySelect", "category"],
      ["agentSelect", "agent"],
      ["abilitySelect", "ability"],
      ["playerSelect", "player"],
    ]) {
      document.getElementById(id).addEventListener("change", (ev) => {
        STATE[key] = ev.target.value;
        STATE.highlightedCallout = null;
        STATE.activePreset = null;
        document.querySelectorAll(".preset-pill").forEach((b) => b.classList.remove("active"));
        if (key === "map") syncMapPills();
        refreshScout();
      });
    }

    bindSeg("sideGroup", "side");
    bindSeg("phaseGroup", "phase");
    bindSeg("ecoGroup", "ecoTier");
    bindSeg("weaponGroup", "weapon");

    // Advanced Filters Slide-Over Drawer
    document.getElementById("openFiltersBtn").addEventListener("click", () => setDrawerOpen(true));
    document.getElementById("closeFiltersBtn").addEventListener("click", () => setDrawerOpen(false));
    document.getElementById("drawerDoneBtn").addEventListener("click", () => setDrawerOpen(false));
    document.getElementById("drawerBackdrop").addEventListener("click", () => setDrawerOpen(false));
    document.getElementById("resetFiltersBtn").addEventListener("click", resetAllFilters);
    document.getElementById("drawerResetBtn").addEventListener("click", resetAllFilters);

    // Contextual Map Lenses
    document.querySelectorAll(".lens-btn").forEach((btn) => {
      btn.addEventListener("click", () => setLens(btn.dataset.lens));
    });

    // Layers Popover
    const layersBtn = document.getElementById("layersPopoverBtn");
    const layersPop = document.getElementById("layersPopover");
    layersBtn.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const willOpen = layersPop.classList.contains("hidden");
      layersPop.classList.toggle("hidden", !willOpen);
      layersBtn.setAttribute("aria-expanded", String(willOpen));
    });
    document.addEventListener("click", (ev) => {
      if (!layersPop.contains(ev.target) && ev.target !== layersBtn) {
        layersPop.classList.add("hidden");
        layersBtn.setAttribute("aria-expanded", "false");
      }
    });

    for (const [id, key] of [
      ["toggleKde", "kde"],
      ["toggleRays", "rays"],
      ["toggleCones", "cones"],
      ["togglePlants", "plants"],
      ["toggleOps", "ops"],
      ["toggleSightlines", "sightlines"],
      ["toggleCallouts", "callouts"],
    ]) {
      document.getElementById(id).addEventListener("change", (ev) => {
        STATE.layers[key] = ev.target.checked;
        renderMapLegend();
        if (STATE.lastData) renderTacticalMap(STATE.lastData);
      });
    }

    // Zoom & Pan Controls (+ / - / Fit + Drag + Wheel + Keyboard)
    const applyZoom = (delta) => {
      STATE.zoom = Math.max(1.0, Math.min(2.8, Number((STATE.zoom + delta).toFixed(2))));
      if (STATE.zoom <= 1.01) { STATE.panX = 0; STATE.panY = 0; }
      if (STATE.lastData) renderTacticalMap(STATE.lastData);
    };
    document.getElementById("zoomInBtn").addEventListener("click", () => applyZoom(0.35));
    document.getElementById("zoomOutBtn").addEventListener("click", () => applyZoom(-0.35));
    document.getElementById("zoomResetBtn").addEventListener("click", () => {
      STATE.zoom = 1.0; STATE.panX = 0; STATE.panY = 0;
      if (STATE.lastData) renderTacticalMap(STATE.lastData);
    });

    const mapFrame = document.getElementById("tacticalMapFrame");
    let dragStart = null;
    mapFrame.addEventListener("pointerdown", (ev) => {
      if (ev.target.closest("button") || STATE.zoom <= 1.01) return;
      dragStart = { x: ev.clientX, y: ev.clientY, px: STATE.panX, py: STATE.panY };
      mapFrame.classList.add("dragging");
    });
    window.addEventListener("pointermove", (ev) => {
      if (!dragStart) return;
      const scale = 1 / STATE.zoom;
      STATE.panX = dragStart.px - (ev.clientX - dragStart.x) * scale;
      STATE.panY = dragStart.py - (ev.clientY - dragStart.y) * scale;
      if (STATE.lastData) renderTacticalMap(STATE.lastData);
    });
    window.addEventListener("pointerup", () => {
      dragStart = null;
      mapFrame.classList.remove("dragging");
    });
    mapFrame.addEventListener("keydown", (ev) => {
      if (ev.key === "+" || ev.key === "=") applyZoom(0.35);
      else if (ev.key === "-") applyZoom(-0.35);
      else if (ev.key === "0") { STATE.zoom = 1.0; STATE.panX = 0; STATE.panY = 0; if (STATE.lastData) renderTacticalMap(STATE.lastData); }
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") {
        showTooltip("");
        setDrawerOpen(false);
        layersPop.classList.add("hidden");
      }
    });

    // 1-Click Light / VCT Editorial Dark Toggle
    document.getElementById("themeToggleBtn").addEventListener("click", (ev) => {
      STATE.darkTheme = !STATE.darkTheme;
      document.body.classList.toggle("theme-dark", STATE.darkTheme);
      ev.currentTarget.setAttribute("aria-pressed", String(STATE.darkTheme));
      document.getElementById("themeToggleLabel").textContent = STATE.darkTheme ? "Daylight" : "VCT Dark";
      if (STATE.lastData) {
        renderTacticalMap(STATE.lastData);
        renderPhaseBars(STATE.lastData.utility);
        renderOperatorPane(STATE.lastData.operator);
        renderComparePane(STATE.lastData.comparison);
      }
    });

    // WCAG AAA CVD-Safe Toggle
    document.getElementById("cvdToggleBtn").addEventListener("click", (ev) => {
      STATE.cvdSafe = !STATE.cvdSafe;
      document.body.classList.toggle("cvd-safe", STATE.cvdSafe);
      ev.currentTarget.classList.toggle("active", STATE.cvdSafe);
      ev.currentTarget.setAttribute("aria-pressed", String(STATE.cvdSafe));
      if (STATE.lastData) {
        renderTacticalMap(STATE.lastData);
        renderPhaseBars(STATE.lastData.utility);
        renderOperatorPane(STATE.lastData.operator);
        renderComparePane(STATE.lastData.comparison);
      }
    });

    // 5 Intel Tabs (Auto-switch map lens cleanly!)
    document.querySelectorAll(".intel-tab").forEach((tab) => {
      tab.addEventListener("click", () => switchTab(tab.dataset.tab, true));
    });

    // Export Markdown Briefing
    document.getElementById("exportMdBtn").addEventListener("click", () => {
      window.location.href = `/api/briefing.md?${buildQuery()}`;
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    init().catch((err) => {
      document.getElementById("primaryHeadlineBar").textContent = `Load error: ${err.message}`;
    });
  });
})();
