(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const STATE = {
    mode: "opponent",
    division: "ALL",
    team: "ALL",
    compareTeam: "Cloud9",
    map: "ascent",
    patch: "ALL",
    comp: "ALL",
    side: "ALL",
    phase: "ALL",
    ecoTier: "ALL",
    category: "PLACEABLE",
    agent: "ALL",
    ability: "ALL",
    player: "ALL",
    weapon: "operator",
    cvdSafe: false,
    layers: { kde: true, rays: true, cones: true, plants: true, ops: true, sightlines: true, callouts: true },
    highlightedCallout: null,
    meta: null,
    lastData: null,
  };

  function palette() {
    if (STATE.cvdSafe) {
      return {
        crimson: "#F97316",
        teal: "#3B82F6",
        amber: "#EAB308",
        smoke: "#38BDF8",
        cone: "#38BDF8",
        plant: "#EC4899",
        heat: [
          "rgba(59, 130, 246, 0.16)",
          "rgba(56, 189, 248, 0.30)",
          "rgba(234, 179, 8, 0.44)",
          "rgba(249, 115, 22, 0.64)",
        ],
      };
    }
    return {
      crimson: "#FF4655",
      teal: "#14B8A6",
      amber: "#F59E0B",
      smoke: "#60A5FA",
      cone: "#38BDF8",
      plant: "#A855F7",
      heat: [
        "rgba(20, 184, 166, 0.14)",
        "rgba(245, 158, 11, 0.28)",
        "rgba(255, 115, 45, 0.42)",
        "rgba(255, 70, 85, 0.62)",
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

  function titleSlug(s) {
    return String(s || "").replace(/[-_]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }

  function formatCompLabel(compLabel) {
    return String(compLabel || "");
  }

  function showTooltip(text) {
    const tip = document.getElementById("mapTooltip");
    if (!text) {
      tip.classList.add("hidden");
      return;
    }
    tip.textContent = text;
    tip.classList.remove("hidden");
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

    fillSelect(document.getElementById("divisionSelect"), opts.divisions || [], "All Circuits", STATE.division);
    fillSelect(document.getElementById("teamSelect"), opts.teams || [], "All Teams", STATE.team);
    STATE.compareTeam = fillSelect(
      document.getElementById("compareTeamSelect"),
      opts.teams || ["Cloud9"],
      null,
      (opts.teams || []).includes("Cloud9") ? "Cloud9" : (opts.teams || ["Cloud9"])[0],
    );
    fillSelect(document.getElementById("patchSelect"), opts.patches || [], "All Patches", STATE.patch, (p) => `Patch ${p}`);
    fillSelect(document.getElementById("compSelect"), opts.comps || [], "All Comps", STATE.comp, formatCompLabel);
    STATE.map = fillSelect(
      document.getElementById("mapSelect"),
      opts.maps || ["ascent"],
      null,
      (opts.maps || []).includes("ascent") ? "ascent" : (opts.maps || ["ascent"])[0],
      (m) => m.toUpperCase(),
    );
    await refreshScout();
  }

  async function refreshScout() {
    const teamSel = document.getElementById("teamSelect");
    teamSel.disabled = STATE.mode !== "opponent";
    if (STATE.mode === "self_c9") {
      teamSel.value = "Cloud9";
      if (STATE.compareTeam === "Cloud9") {
        STATE.compareTeam = "Cloud9 GC";
        const cmpSel = document.getElementById("compareTeamSelect");
        if ([...cmpSel.options].some((o) => o.value === "Cloud9 GC")) cmpSel.value = "Cloud9 GC";
      }
    }
    if (STATE.mode === "self_c9_gc") {
      teamSel.value = "Cloud9 GC";
      if (STATE.compareTeam === "Cloud9 GC") {
        STATE.compareTeam = "Cloud9";
        const cmpSel = document.getElementById("compareTeamSelect");
        if ([...cmpSel.options].some((o) => o.value === "Cloud9")) cmpSel.value = "Cloud9";
      }
    }

    const res = await fetch(`/api/scout?${buildQuery()}`);
    if (!res.ok) return;
    const data = await res.json();
    STATE.lastData = data;

    document.getElementById("latencyBadge").textContent = `${data.latency_ms} ms`;
    const scoped = data.scoped_options || {};
    fillSelect(document.getElementById("agentSelect"), scoped.agents || [], "All Agents", STATE.agent, titleSlug);
    fillSelect(document.getElementById("abilitySelect"), scoped.abilities || [], "All Abilities", STATE.ability, titleSlug);
    fillSelect(document.getElementById("playerSelect"), scoped.players || [], "All Players", STATE.player);

    const mapName = (data.map_geometry && data.map_geometry.display_name) || STATE.map.toUpperCase();
    document.getElementById("mapHeadline").textContent = mapName.toUpperCase();
    const patchTag = STATE.patch === "ALL" ? "All Patches" : `Patch ${STATE.patch}`;
    const ecoTag = STATE.ecoTier === "ALL" ? "All Eco" : titleSlug(STATE.ecoTier);
    document.getElementById("mapSubHeadline").textContent =
      `${STATE.side === "ALL" ? "Both Sides" : titleSlug(STATE.side)} · ${STATE.phase} · ${patchTag} · ${ecoTag}`;

    const leadCluster = (data.utility.clusters || [])[0];
    document.getElementById("primaryHeadlineBar").textContent = leadCluster
      ? leadCluster.headline
      : (data.operator.headline || "No verified events match the current filters.");

    renderTacticalMap(data);
    renderPhaseBars(data.utility);
    renderKpis(data);
    renderUtilityCards(data.utility);
    renderOperatorPane(data.operator);
    renderAntiStratPane(data.anti_strat);
    renderComparePane(data.comparison);
    renderAuditPane(data);
  }

  function heatColor(val, pal) {
    if (val < 0.22) return pal.heat[0];
    if (val < 0.45) return pal.heat[1];
    if (val < 0.72) return pal.heat[2];
    return pal.heat[3];
  }

  function renderTacticalMap(data) {
    const frame = document.getElementById("tacticalMapFrame");
    const oldSvg = frame.querySelector("svg");
    if (oldSvg) oldSvg.remove();

    const pal = palette();
    const W = 720;
    const H = 720;
    const PAD = 34;
    const inner = W - PAD * 2;
    const px = (u) => PAD + Math.max(0, Math.min(1, Number(u))) * inner;
    const py = (v) => PAD + Math.max(0, Math.min(1, Number(v))) * inner;

    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${STATE.map} CAD tactical scouting map` });
    const defs = svgEl("defs");
    const markerAmber = svgEl("marker", { id: "arrowAmber", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" });
    markerAmber.appendChild(svgEl("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: pal.amber }));
    defs.appendChild(markerAmber);
    const markerTeal = svgEl("marker", { id: "arrowTeal", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" });
    markerTeal.appendChild(svgEl("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: pal.teal }));
    defs.appendChild(markerTeal);
    const blur = svgEl("filter", { id: "kdeBlur", x: "-20%", y: "-20%", width: "140%", height: "140%" });
    blur.appendChild(svgEl("feGaussianBlur", { stdDeviation: "14" }));
    defs.appendChild(blur);
    svg.appendChild(defs);

    // Layer 0: CAD Grid Background (Zero copyrighted Riot PNGs)
    const gGrid = svgEl("g", { id: "layer-cad-grid" });
    gGrid.appendChild(svgEl("rect", { x: 0, y: 0, width: W, height: H, fill: "#090E14" }));
    for (let i = 0; i <= 12; i += 1) {
      const pos = PAD + (i / 12) * inner;
      const stroke = i % 3 === 0 ? "#1F2B3A" : "#121B24";
      gGrid.appendChild(svgEl("line", { x1: pos, y1: PAD, x2: pos, y2: H - PAD, stroke, "stroke-width": 1 }));
      gGrid.appendChild(svgEl("line", { x1: PAD, y1: pos, x2: W - PAD, y2: pos, stroke, "stroke-width": 1 }));
    }
    gGrid.appendChild(svgEl("rect", { x: PAD, y: PAD, width: inner, height: inner, fill: "none", stroke: "#28374A", "stroke-width": 1.2 }));
    svg.appendChild(gGrid);

    // Layer 0.5: Playable CAD Footprint Convex Hull (100% pure geometry from numeric callouts, 0 Riot PNGs)
    const callouts = (data.map_geometry && data.map_geometry.callouts) || [];
    const hullPts = (data.map_geometry && data.map_geometry.hull) || [];
    const gHull = svgEl("g", { id: "layer-hull" });
    if (hullPts.length >= 3) {
      const hullStr = hullPts.map(([hu, hv]) => `${px(hu)},${py(hv)}`).join(" ");
      gHull.appendChild(svgEl("polygon", {
        points: hullStr,
        fill: "#111A26", "fill-opacity": 0.62,
        stroke: "#334A66", "stroke-width": 1.6, "stroke-dasharray": "7 3",
      }));
    }
    svg.appendChild(gHull);

    // Layer 1: Semantic CAD Corridors & Site Bounding Zones
    const gCorr = svgEl("g", { id: "layer-corridors" });
    const gSites = svgEl("g", { id: "layer-sites" });
    const byRegion = {};
    for (const c of callouts) {
      const k = c.super_region || "Mid";
      if (!byRegion[k]) byRegion[k] = [];
      byRegion[k].push(c);
    }

    // Cross-region corridor links (nearest neighbors across entire callout graph for crisp floorplan skeleton)
    for (let i = 0; i < callouts.length; i += 1) {
      for (let j = i + 1; j < callouts.length; j += 1) {
        const d = Math.hypot(callouts[i].u - callouts[j].u, callouts[i].v - callouts[j].v);
        if (d < 0.21) {
          gCorr.appendChild(svgEl("line", {
            x1: px(callouts[i].u), y1: py(callouts[i].v), x2: px(callouts[j].u), y2: py(callouts[j].v),
            stroke: "#1E2B3B", "stroke-width": 18, "stroke-linecap": "round", opacity: 0.52,
          }));
          gCorr.appendChild(svgEl("line", {
            x1: px(callouts[i].u), y1: py(callouts[i].v), x2: px(callouts[j].u), y2: py(callouts[j].v),
            stroke: "#2C3E55", "stroke-width": 1.1, "stroke-dasharray": "3 4", opacity: 0.55,
          }));
        }
      }
    }

    for (const [reg, nodes] of Object.entries(byRegion)) {
      if (nodes.length >= 2) {
        const minU = Math.min(...nodes.map((n) => n.u));
        const maxU = Math.max(...nodes.map((n) => n.u));
        const minV = Math.min(...nodes.map((n) => n.v));
        const maxV = Math.max(...nodes.map((n) => n.v));
        const cx = (minU + maxU) / 2;
        const cy = (minV + maxV) / 2;
        const isSite = ["A", "B", "C"].includes(reg);
        if (isSite) {
          const padBox = 18;
          const bx = Math.max(PAD, px(minU) - padBox);
          const by = Math.max(PAD, py(minV) - padBox);
          const bw = Math.min(W - PAD - bx, Math.max(64, px(maxU) - px(minU) + padBox * 2));
          const bh = Math.min(H - PAD - by, Math.max(64, py(maxV) - py(minV) + padBox * 2));
          const strokeCol = reg === "A" ? pal.crimson : (reg === "B" ? pal.teal : pal.amber);
          gSites.appendChild(svgEl("rect", {
            x: bx, y: by, width: bw, height: bh, rx: 4,
            fill: strokeCol, "fill-opacity": 0.055,
            stroke: strokeCol, "stroke-opacity": 0.35, "stroke-dasharray": "6 4", "stroke-width": 1.3,
          }));
          const siteLbl = svgEl("text", {
            x: bx + 8, y: by + 18,
            fill: strokeCol, "fill-opacity": 0.65,
            "font-family": "Space Grotesk, sans-serif", "font-size": 15, "font-weight": 700,
          });
          siteLbl.textContent = `SITE ${reg}`;
          gSites.appendChild(siteLbl);
        } else {
          const maxR = Math.max(0.07, ...nodes.map((n) => Math.hypot(n.u - cx, n.v - cy)));
          gSites.appendChild(svgEl("circle", {
            cx: px(cx), cy: py(cy), r: maxR * inner * 0.85,
            fill: "rgba(148,163,184,0.03)", stroke: "#233041", "stroke-dasharray": "3 5", "stroke-width": 1,
          }));
        }
      }
    }
    svg.appendChild(gCorr);

    // Explicit ATK SPAWN & DEF SPAWN CAD badges for 1-second map orientation recognition
    const drawSpawnBadge = (pt, text, col) => {
      if (!Array.isArray(pt) || pt.length < 2) return;
      const sx = Math.max(PAD + 34, Math.min(W - PAD - 34, px(pt[0])));
      const sy = Math.max(PAD + 14, Math.min(H - PAD - 14, py(pt[1])));
      gSites.appendChild(svgEl("rect", {
        x: sx - 32, y: sy - 9, width: 64, height: 17, rx: 3,
        fill: "#0A0F16", "fill-opacity": 0.88, stroke: col, "stroke-width": 1.1,
      }));
      const lbl = svgEl("text", {
        x: sx, y: sy + 3, fill: col,
        "font-family": "JetBrains Mono, monospace", "font-size": 9, "font-weight": 700, "text-anchor": "middle",
      });
      lbl.textContent = text;
      gSites.appendChild(lbl);
    };
    drawSpawnBadge(data.map_geometry && data.map_geometry.atk_spawn, "ATK SPAWN", pal.crimson);
    drawSpawnBadge(data.map_geometry && data.map_geometry.def_spawn, "DEF SPAWN", pal.teal);

    svg.appendChild(gSites);

    // Layer 2: Smooth Gaussian-blurred KDE Density Heatmap
    if (STATE.layers.kde && Array.isArray(data.utility.kde_grid) && data.utility.kde_grid.length > 0) {
      const grid = data.utility.kde_grid;
      const gsz = grid.length;
      const cell = inner / gsz;
      const heatG = svgEl("g", { id: "layer-kde", filter: "url(#kdeBlur)", opacity: "0.88" });
      for (let r = 0; r < gsz; r += 1) {
        for (let c = 0; c < gsz; c += 1) {
          const val = grid[r][c];
          if (val < 0.16) continue;
          heatG.appendChild(svgEl("circle", {
            cx: PAD + (c + 0.5) * cell, cy: PAD + (r + 0.5) * cell, r: cell * 0.95,
            fill: heatColor(val, pal),
          }));
        }
      }
      svg.appendChild(heatG);
    }

    // Layer 3: Advisory +/-18 deg Throw Uncertainty Cones (V11 Spatial Honesty)
    if (STATE.layers.cones) {
      const gCones = svgEl("g", { id: "layer-cones" });
      for (const cl of (data.utility.clusters || []).slice(0, 12)) {
        const cone = cl.uncertainty_cone || [];
        if (cone.length === 3) {
          const pts = cone.map(([cu, cv]) => `${px(cu)},${py(cv)}`).join(" ");
          gCones.appendChild(svgEl("polygon", {
            points: pts,
            fill: pal.cone, "fill-opacity": 0.16,
            stroke: pal.cone, "stroke-opacity": 0.55, "stroke-width": 1.1, "stroke-dasharray": "3 2",
          }));
        }
      }
      svg.appendChild(gCones);
    }

    // Layer 4: Callout Blueprint Nodes & Labels
    if (STATE.layers.callouts) {
      const gCall = svgEl("g", { id: "layer-callouts" });
      for (const c of callouts) {
        const cx = px(c.u);
        const cy = py(c.v);
        gCall.appendChild(svgEl("rect", { x: cx - 2.5, y: cy - 2.5, width: 5, height: 5, fill: "#3B4B61" }));
        const lbl = svgEl("text", { x: cx, y: cy + 12, fill: "#7C8FA6", "font-family": "JetBrains Mono, monospace", "font-size": 9, "text-anchor": "middle" });
        lbl.textContent = c.region || c.label;
        gCall.appendChild(lbl);
      }
      svg.appendChild(gCall);
    }

    // Layer 5: Spike Plant Site Hotspots (Upward Triangle Markers)
    if (STATE.layers.plants && data.plants && Array.isArray(data.plants.hotspots)) {
      const gPlants = svgEl("g", { id: "layer-plants" });
      for (const sp of data.plants.hotspots.slice(0, 12)) {
        const sx = px(sp.u);
        const sy = py(sp.v);
        const r = Math.max(7, Math.min(13, 5 + Math.sqrt(sp.plants) * 1.4));
        const tri = svgEl("polygon", {
          points: `${sx},${sy - r} ${sx + r * 0.9},${sy + r * 0.75} ${sx - r * 0.9},${sy + r * 0.75}`,
          fill: pal.plant, "fill-opacity": 0.75, stroke: "#FFFFFF", "stroke-width": 1.1, class: "sv-pin",
        });
        tri.addEventListener("mouseenter", () => {
          showTooltip(`Spike Plant (${titleSlug(sp.side)}) @ ${sp.callout} · ${sp.plants} plants · ${sp.win_pct}% win (Wilson LB ${sp.wilson_lb_pct}%)`);
        });
        tri.addEventListener("mouseleave", () => showTooltip(""));
        gPlants.appendChild(tri);
      }
      svg.appendChild(gPlants);
    }

    // Layer 6: Top-12 Utility Hotspot Bubbles + Aim Ray Vectors
    const gUtil = svgEl("g", { id: "layer-utility" });
    const placedLabels = [];
    for (const cl of (data.utility.clusters || []).slice(0, 12)) {
      const cx = px(cl.u);
      const cy = py(cl.v);
      const isHi = STATE.highlightedCallout && STATE.highlightedCallout === cl.callout;
      const r = Math.max(9, Math.min(24, 7 + Math.sqrt(cl.rounds_with_cast) * 2.2));
      const color = cl.category === "PLACEABLE" ? pal.amber : (cl.category === "RECON" ? pal.teal : pal.smoke);

      if (STATE.layers.rays && cl.aim_samples > 0 && Math.hypot(cl.mean_aim_du, cl.mean_aim_dv) > 0.05) {
        const ex = px(cl.u + cl.mean_aim_du * 0.095);
        const ey = py(cl.v + cl.mean_aim_dv * 0.095);
        gUtil.appendChild(svgEl("line", {
          x1: cx, y1: cy, x2: ex, y2: ey,
          stroke: cl.category === "PLACEABLE" ? pal.amber : pal.teal,
          "stroke-width": isHi ? 3 : 2,
          "marker-end": cl.category === "PLACEABLE" ? "url(#arrowAmber)" : "url(#arrowTeal)",
          opacity: 0.92,
        }));
      }

      const circ = svgEl("circle", {
        cx, cy, r: isHi ? r + 4 : r,
        fill: color, "fill-opacity": isHi ? 0.64 : 0.38,
        stroke: isHi ? "#FFFFFF" : color, "stroke-width": isHi ? 2.5 : 1.7,
        class: "sv-pin",
      });
      circ.addEventListener("mouseenter", () => {
        const liftStr = cl.win_lift_pct !== null && cl.win_lift_pct !== undefined
          ? ` · Win Lift ${cl.win_lift_pct >= 0 ? "+" : ""}${cl.win_lift_pct}%`
          : "";
        const styleStr = cl.cast_style && cl.cast_style !== "Unclassified" ? ` · ${cl.cast_style}` : "";
        showTooltip(`${cl.ability_name} (${cl.category}) @ ${cl.callout} · ${cl.rounds_with_cast}/${cl.total_rounds} (${cl.rate_pct}%, LB ${cl.wilson_lb_pct}%${liftStr}${styleStr}) · ${cl.phase}`);
      });
      circ.addEventListener("mouseleave", () => showTooltip(""));
      gUtil.appendChild(circ);

      const collides = placedLabels.some(([lx, ly]) => Math.hypot(lx - cx, ly - cy) < 26);
      if (!collides || isHi) {
        placedLabels.push([cx, cy]);
        const pctLbl = svgEl("text", { x: cx, y: cy + 3.5, fill: "#FFFFFF", "font-family": "JetBrains Mono, monospace", "font-size": 9.5, "font-weight": 700, "text-anchor": "middle", "pointer-events": "none" });
        pctLbl.textContent = `${Math.round(cl.rate_pct)}%`;
        gUtil.appendChild(pctLbl);
      }
    }
    svg.appendChild(gUtil);

    // Layer 6.5: Operator / Odin Kill Sightlines (Shooter -> Victim vectors proving aggro vs anchor angles)
    if (STATE.layers.sightlines && Array.isArray(data.operator.sightlines)) {
      const gSl = svgEl("g", { id: "layer-sightlines" });
      for (const sl of data.operator.sightlines.slice(0, 28)) {
        const x1 = px(sl.au);
        const y1 = py(sl.av);
        const x2 = px(sl.tu);
        const y2 = py(sl.tv);
        const aggro = sl.phase === "0-20s";
        const col = aggro ? pal.crimson : pal.teal;
        const line = svgEl("line", {
          x1, y1, x2, y2,
          stroke: col, "stroke-width": Math.min(2.8, 1.3 + sl.w * 0.35),
          "stroke-dasharray": aggro ? "5 3" : "2 3", "stroke-opacity": 0.78, class: "sv-pin",
        });
        const tip = `${titleSlug(sl.weapon)} Sightline · ${sl.player} (${titleSlug(sl.agent)}): ${sl.callout} -> ${sl.target_callout} (${sl.phase}, ${sl.w} kill${sl.w > 1 ? "s" : ""})`;
        line.addEventListener("mouseenter", () => showTooltip(tip));
        line.addEventListener("mouseleave", () => showTooltip(""));
        gSl.appendChild(line);
        // Target 'X' mark at victim elimination coordinates
        const mSz = 3.5;
        gSl.appendChild(svgEl("line", { x1: x2 - mSz, y1: y2 - mSz, x2: x2 + mSz, y2: y2 + mSz, stroke: col, "stroke-width": 1.3, "pointer-events": "none" }));
        gSl.appendChild(svgEl("line", { x1: x2 - mSz, y1: y2 + mSz, x2: x2 + mSz, y2: y2 - mSz, stroke: col, "stroke-width": 1.3, "pointer-events": "none" }));
      }
      svg.appendChild(gSl);
    }

    // Layer 7: Operator / Odin Angle Pins
    if (STATE.layers.ops) {
      const gOps = svgEl("g", { id: "layer-ops" });
      for (const ap of (data.operator.angle_points || []).slice(0, 35)) {
        const ax = px(ap.u);
        const ay = py(ap.v);
        const aggro = ap.phase === "0-20s";
        const sz = Math.max(6, Math.min(11, 5 + ap.w));
        const pin = aggro
          ? svgEl("rect", { x: ax - sz / 2, y: ay - sz / 2, width: sz, height: sz, fill: pal.crimson, stroke: "#FFF", "stroke-width": 1.1, class: "sv-pin" })
          : svgEl("polygon", { points: `${ax},${ay - sz} ${ax + sz},${ay} ${ax},${ay + sz} ${ax - sz},${ay}`, fill: pal.teal, stroke: "#05110F", "stroke-width": 1.1, class: "sv-pin" });
        pin.addEventListener("mouseenter", () => {
          showTooltip(`${titleSlug(ap.weapon)} · ${ap.player} (${titleSlug(ap.agent)}) @ ${ap.callout} · ${ap.phase} (${ap.w} duels)`);
        });
        pin.addEventListener("mouseleave", () => showTooltip(""));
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
    for (const [label, fillCol] of [["0-20s", pal.crimson], ["20-40s", pal.teal], ["40s+", pal.amber]]) {
      const cnt = Number(pt[label] || 0);
      const pct = total > 0 ? Math.round((100 * cnt) / total) : 0;
      const row = el("div", "pbar-row");
      row.appendChild(el("span", "", label));
      const tr = el("div", "pbar-track");
      const barSvg = svgEl("svg", { viewBox: "0 0 100 10", preserveAspectRatio: "none", class: "sv-bar-svg" });
      if (pct > 0) barSvg.appendChild(svgEl("rect", { x: 0, y: 0, width: pct, height: 10, fill: fillCol }));
      tr.appendChild(barSvg);
      row.appendChild(tr);
      row.appendChild(el("span", "", `${cnt} (${pct}%)`));
      wrap.appendChild(row);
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
      ? ` · Lift ${lead.win_lift_pct >= 0 ? "+" : ""}${lead.win_lift_pct}%`
      : "";
    const boxes = [
      [
        "Top Wilson LB",
        lead ? `${lead.wilson_lb_pct}%` : "N/A",
        lead ? `${lead.rounds_with_cast}/${lead.total_rounds} rnds${liftTxt}` : "No sample",
      ],
      [
        "Predictability (H)",
        pred.score !== null && pred.score !== undefined ? `${pred.score}/100` : "N/A",
        pred.tier ? `${pred.tier} · ${pred.entropy_bits ?? 0}b (${pred.bins || 0} zones)` : "No sample",
      ],
      [
        "Op Buy / Glass",
        op.buy_rate_pct !== null && op.buy_rate_pct !== undefined ? `${op.buy_rate_pct}%` : "N/A",
        `GC: ${op.glass_cannon_pct ?? "N/A"}% · FB: ${op.first_blood_win_pct ?? "N/A"}%`,
      ],
      [
        "Post-Plant / Retake",
        plants.postplant_win_pct !== null && plants.postplant_win_pct !== undefined ? `${plants.postplant_win_pct}%` : "N/A",
        `Retake: ${plants.defender_retake_win_pct ?? "N/A"}% (${plants.attacker_plants || 0} pl)`,
      ],
    ];
    for (const [lbl, val, sub] of boxes) {
      const b = el("div", "kpi-box");
      b.appendChild(el("span", "kpi-label", lbl));
      b.appendChild(el("span", "kpi-val", val));
      b.appendChild(el("span", "kpi-sub", sub));
      row.appendChild(b);
    }
  }

  function renderUtilityCards(util) {
    const wrap = document.getElementById("utilityCards");
    clear(wrap);
    const list = util.clusters || [];
    if (list.length === 0) {
      wrap.appendChild(el("div", "audit-row", "No utility clusters found for these filters. Try widening Map, Patch, or Category."));
      return;
    }
    for (const cl of list) {
      const card = el("div", `intel-card cat-${cl.category}`);
      const top = el("div", "card-top");
      top.appendChild(el("span", "card-tag", `${cl.category} · ${cl.phase}`));
      top.appendChild(el("span", "card-ev", `${cl.rounds_with_cast}/${cl.total_rounds} (${cl.rate_pct}% | LB ${cl.wilson_lb_pct}%)`));
      if (cl.win_lift_pct !== null && cl.win_lift_pct !== undefined) {
        const cls = cl.win_lift_pct >= 0 ? "lift-pos" : "lift-neg";
        const sign = cl.win_lift_pct >= 0 ? "+" : "";
        top.appendChild(el("span", cls, `Win Lift ${sign}${cl.win_lift_pct}%`));
      }
      if (cl.cast_style && cl.cast_style !== "Unclassified") {
        const sCls = cl.cast_style === "Reactive" ? "style-chip reactive" : "style-chip";
        const pctTxt = cl.set_lineup_pct !== null && cl.set_lineup_pct !== undefined ? ` ${Math.round(cl.set_lineup_pct)}%` : "";
        top.appendChild(el("span", sCls, `${cl.cast_style}${cl.cast_style === "Set Lineup" ? pctTxt : ""}`));
      }
      card.appendChild(top);
      card.appendChild(el("div", "card-title", `${cl.ability_name} @ ${cl.callout} (${titleSlug(cl.side)})`));
      const who = cl.players && cl.players.length ? ` · ${cl.players.join(", ")}` : "";
      const wrTxt = cl.round_win_pct !== null && cl.round_win_pct !== undefined ? ` · Rnd Win ${cl.round_win_pct}%` : "";
      card.appendChild(el("div", "card-body", `${cl.team} · ${titleSlug(cl.agent)}${who}${wrTxt}${cl.low_rate_1hz ? " [1Hz]" : " [5Hz]"}`));
      card.addEventListener("click", () => {
        STATE.highlightedCallout = STATE.highlightedCallout === cl.callout ? null : cl.callout;
        if (STATE.lastData) renderTacticalMap(STATE.lastData);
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
    const mSvg = svgEl("svg", { viewBox: "0 0 100 10", preserveAspectRatio: "none", class: "sv-bar-svg" });
    if (gcPct > 0) mSvg.appendChild(svgEl("rect", { x: 0, y: 0, width: gcPct, height: 10, fill: pal.crimson }));
    if (100 - gcPct > 0) mSvg.appendChild(svgEl("rect", { x: gcPct, y: 0, width: Math.max(0, 100 - gcPct), height: 10, fill: pal.teal }));
    meter.appendChild(mSvg);
    sum.appendChild(meter);
    sum.appendChild(el("div", "card-body", `Glass Cannon: ${op.glass_cannon_rounds} rnds (${op.glass_cannon_pct ?? "N/A"}%) · Full Buy: ${op.full_buy_rounds} rnds · Aggro 0–20s: ${op.aggressive_0_20s_pct ?? "N/A"}%`));

    const plWrap = document.getElementById("operatorPlayers");
    clear(plWrap);
    for (const tp of (op.top_players || [])) {
      const card = el("div", "intel-card");
      const top = el("div", "card-top");
      top.appendChild(el("span", "card-tag", `${tp.team} · ${titleSlug(tp.agent)}`));
      top.appendChild(el("span", "card-ev", `${tp.weapon_rounds} rnds · ${tp.kills} K`));
      card.appendChild(top);
      card.appendChild(el("div", "card-title", tp.player));
      card.appendChild(el("div", "card-body", `Early 0–20s: ${tp.early_pct ?? "N/A"}% · Glass Cannon: ${tp.glass_pct ?? "N/A"}% · FK/FD: ${tp.first_kills}/${tp.first_deaths}`));
      plWrap.appendChild(card);
    }
    if (!(op.top_players || []).length) {
      plWrap.appendChild(el("div", "audit-row", "No Operator/Odin players match active filters."));
    }

    const trWrap = document.getElementById("operatorTransfers");
    clear(trWrap);
    for (const tr of (op.top_transfers || [])) {
      const r = el("div", "transfer-row");
      const fAg = tr.from_agent ? ` (${titleSlug(tr.from_agent)})` : "";
      const tAg = tr.to_agent ? ` (${titleSlug(tr.to_agent)})` : "";
      r.appendChild(el("span", "", `${tr.from}${fAg} -> ${tr.to}${tAg}`));
      r.appendChild(el("span", "card-ev", `${tr.count}x`));
      trWrap.appendChild(r);
    }
    if (!(op.top_transfers || []).length) {
      trWrap.appendChild(el("div", "audit-row", "No round-to-round weapon transfers detected."));
    }

    const agTrWrap = document.getElementById("operatorAgentTransfers");
    clear(agTrWrap);
    for (const atr of (op.agent_transfers || [])) {
      const r = el("div", "transfer-row");
      r.appendChild(el("span", "", `${titleSlug(atr.from_agent)} -> ${titleSlug(atr.to_agent)}`));
      r.appendChild(el("span", "card-ev", `${atr.count}x`));
      agTrWrap.appendChild(r);
    }
    if (!(op.agent_transfers || []).length) {
      agTrWrap.appendChild(el("div", "audit-row", "No cross-agent weapon shifts detected."));
    }
  }

  function renderAntiStratPane(anti) {
    const tBox = document.getElementById("timeoutChecklistBox");
    clear(tBox);
    tBox.appendChild(el("div", "timeout-head", "3-BULLET TIMEOUT CHECKLIST (15s CALL)"));
    for (const bullet of (anti.timeout_checklist || [])) {
      tBox.appendChild(el("div", "timeout-item", bullet));
    }

    const cap = document.getElementById("antiStratCaption");
    cap.textContent = anti.mode.startsWith("self")
      ? `Self-Scouting predictability audit for ${anti.target_team}.`
      : `Counter-utility anti-strat solutions for Cloud9 vs ${anti.target_team === "ALL" ? "Pro Field" : anti.target_team}.`;
    const wrap = document.getElementById("antiStratCards");
    clear(wrap);
    for (const rec of (anti.recommendations || [])) {
      const card = el("div", `intel-card risk-${rec.risk}`);
      const top = el("div", "card-top");
      top.appendChild(el("span", "card-tag", `${rec.risk} · ${rec.phase}`));
      top.appendChild(el("span", "card-ev", rec.counter_agents));
      card.appendChild(top);
      card.appendChild(el("div", "card-title", `${rec.ability} @ ${rec.callout}`));
      card.appendChild(el("div", "card-body", `${rec.evidence} — ${rec.prescription}`));
      wrap.appendChild(card);
    }
    document.getElementById("briefingHash").textContent = `SHA-256: ${anti.sha256 || "--"}`;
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
      [cmp.callout_jsd.toFixed(2), "Callout JSD [0–1]"],
      [cmp.phase_jsd.toFixed(2), "Phase Timing JSD"],
      [cmp.predictability_a && cmp.predictability_a.score !== null ? `${cmp.predictability_a.score}/100` : "N/A", `${cmp.team_a} Pred.`],
      [cmp.predictability_b && cmp.predictability_b.score !== null ? `${cmp.predictability_b.score}/100` : "N/A", `${cmp.team_b} Pred.`],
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
      const top = el("div", "card-top");
      top.appendChild(el("span", "card-title", d.callout));
      const sign = d.delta_pct >= 0 ? "+" : "";
      top.appendChild(el("span", d.delta_pct >= 0 ? "lift-pos" : "lift-neg", `${sign}${d.delta_pct}% delta`));
      card.appendChild(top);
      card.appendChild(el("div", "card-body", `${cmp.team_a}: ${d.team_a_pct}% vs ${cmp.team_b}: ${d.team_b_pct}%`));

      const barSvg = svgEl("svg", { viewBox: "0 0 100 10", preserveAspectRatio: "none", class: "sv-bar-svg" });
      barSvg.appendChild(svgEl("rect", { x: 0, y: 1, width: Math.min(100, d.team_a_pct), height: 4, fill: pal.teal }));
      barSvg.appendChild(svgEl("rect", { x: 0, y: 6, width: Math.min(100, d.team_b_pct), height: 4, fill: pal.crimson }));
      card.appendChild(barSvg);
      card.addEventListener("click", () => {
        STATE.highlightedCallout = STATE.highlightedCallout === d.callout ? null : d.callout;
        if (STATE.lastData) renderTacticalMap(STATE.lastData);
      });
      list.appendChild(card);
    }
    if (!(cmp.top_divergences || []).length) {
      list.appendChild(el("div", "audit-row", "No overlapping utility records to compare under active map/side filters."));
    }
  }

  function renderAuditPane(data) {
    const box = document.getElementById("auditDetails");
    clear(box);
    const meta = (STATE.meta && STATE.meta.meta) || {};
    const plants = data.plants || {};
    const rows = [
      ["Full Corpus Integrity", `${meta.valid_games_scanned || 0} valid finished games scanned from ${meta.series_scanned || 0} series (rolled-back & invalid sessions quarantined).`],
      ["Ability Supplement Join", `${Number(meta.ability_casts_joined || 0).toLocaleString("en-US")} 3D casts joined via grid_event_id (${meta.quality_ok_pct ?? "--"}% quality=ok; ${Number(meta.in_grid_false_skipped || 0).toLocaleString("en-US")} between-round in_grid=false casts filtered).`],
      ["Team ID Unification", `${meta.team_aliases_merged || 0} historical team aliases merged by GRID team_id via meta/teams.csv (e.g., Blue Otter GC -> SEN Otters; duplicate Shopify Rebellion Gold IDs separated by season).`],
      ["Current Filter Quality", `${data.utility.total_casts || 0} casts across ${data.utility.total_clusters || 0} hotspots (${data.utility.quality_ok_pct ?? "N/A"}% ok).`],
      ["Post-Plant & Retake", `Attacker Post-Plant Win: ${plants.postplant_win_pct ?? "N/A"}% (${plants.attacker_plants || 0} plants) · Defender Retake Win: ${plants.defender_retake_win_pct ?? "N/A"}% (${plants.defender_retake_attempts || 0} attempts).`],
      ["Coordinate Projection", "Cross-axis mapping u = game_y*xM + xS, v = game_x*yM + yS + +/-18 deg throw cones validated across all active maps."],
      ["Sampling Caveats", (meta.caveats || []).join(" ")],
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
      const top = el("div", "card-top");
      top.appendChild(el("span", "card-tag", `${titleSlug(sp.side)} · ${sp.plants} plants`));
      top.appendChild(el("span", "card-ev", `Win ${sp.win_pct}% (LB ${sp.wilson_lb_pct}%)`));
      card.appendChild(top);
      card.appendChild(el("div", "card-title", sp.callout));
      pList.appendChild(card);
    }
    if (!(plants.hotspots || []).length) {
      pList.appendChild(el("div", "audit-row", "No spike plant records match active map/side/patch filters."));
    }
  }

  function bindSeg(groupId, stateKey) {
    const group = document.getElementById(groupId);
    group.addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-val]");
      if (!btn) return;
      for (const b of group.querySelectorAll("button")) b.classList.remove("active");
      btn.classList.add("active");
      STATE[stateKey] = btn.dataset.val;
      refreshScout();
    });
  }

  function bindEvents() {
    document.querySelectorAll(".mode-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".mode-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        STATE.mode = btn.dataset.mode;
        STATE.player = "ALL";
        STATE.agent = "ALL";
        STATE.ability = "ALL";
        STATE.highlightedCallout = null;
        if (STATE.mode.startsWith("self")) {
          document.querySelector('.intel-tab[data-tab="antistrat"]').click();
        }
        refreshScout();
      });
    });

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
        refreshScout();
      });
    }

    bindSeg("sideGroup", "side");
    bindSeg("phaseGroup", "phase");
    bindSeg("ecoGroup", "ecoTier");
    bindSeg("weaponGroup", "weapon");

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
        if (STATE.lastData) renderTacticalMap(STATE.lastData);
      });
    }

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

    document.querySelectorAll(".intel-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".intel-tab").forEach((t) => {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        document.querySelectorAll(".intel-pane").forEach((p) => p.classList.remove("active"));
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");
        document.getElementById(`pane-${tab.dataset.tab}`).classList.add("active");
      });
    });

    document.getElementById("resetFiltersBtn").addEventListener("click", () => {
      STATE.division = "ALL";
      STATE.team = "ALL";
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
      document.getElementById("divisionSelect").value = "ALL";
      document.getElementById("teamSelect").value = "ALL";
      document.getElementById("patchSelect").value = "ALL";
      document.getElementById("compSelect").value = "ALL";
      document.getElementById("categorySelect").value = "PLACEABLE";
      ["sideGroup", "phaseGroup", "ecoGroup"].forEach((gid) => {
        const g = document.getElementById(gid);
        g.querySelectorAll("button").forEach((b) => b.classList.toggle("active", b.dataset.val === "ALL"));
      });
      document.getElementById("weaponGroup").querySelectorAll("button").forEach((b) => b.classList.toggle("active", b.dataset.val === "operator"));
      refreshScout();
    });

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
