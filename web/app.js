(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const STATE = {
    mode: "opponent",
    division: "ALL",
    team: "ALL",
    map: "ascent",
    side: "ALL",
    phase: "ALL",
    category: "PLACEABLE",
    agent: "ALL",
    ability: "ALL",
    player: "ALL",
    weapon: "operator",
    layers: { kde: true, rays: true, ops: true, callouts: true },
    highlightedCallout: null,
    meta: null,
    lastData: null,
  };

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
      map: STATE.map,
      side: STATE.side,
      phase: STATE.phase,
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

    document.getElementById("corpusBadge").textContent =
      `${payload.meta.valid_games_scanned || 0} Valid Games · ${payload.meta.ability_casts_joined || 0} Casts`;
    document.getElementById("qualityBadge").textContent =
      `5Hz/1Hz ok: ${payload.meta.quality_ok_pct ?? "--"}%`;

    fillSelect(document.getElementById("divisionSelect"), opts.divisions || [], "All Circuits", STATE.division);
    fillSelect(document.getElementById("teamSelect"), opts.teams || [], "All Teams", STATE.team);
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
    if (STATE.mode === "self_c9") teamSel.value = "Cloud9";
    if (STATE.mode === "self_c9_gc") teamSel.value = "Cloud9 GC";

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
    document.getElementById("mapSubHeadline").textContent =
      `${STATE.side === "ALL" ? "Both Sides" : titleSlug(STATE.side)} · Phase: ${STATE.phase} · Class: ${STATE.category}`;

    // Sharp coaching headline banner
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
    renderAuditPane(data);
  }

  function heatColor(val) {
    if (val < 0.22) return "rgba(20, 184, 166, 0.14)";
    if (val < 0.45) return "rgba(245, 158, 11, 0.28)";
    if (val < 0.72) return "rgba(255, 115, 45, 0.42)";
    return "rgba(255, 70, 85, 0.62)";
  }

  function renderTacticalMap(data) {
    const frame = document.getElementById("tacticalMapFrame");
    const oldSvg = frame.querySelector("svg");
    if (oldSvg) oldSvg.remove();

    const W = 720;
    const H = 720;
    const PAD = 34;
    const inner = W - PAD * 2;
    const px = (u) => PAD + Math.max(0, Math.min(1, Number(u))) * inner;
    const py = (v) => PAD + Math.max(0, Math.min(1, Number(v))) * inner;

    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${STATE.map} tactical scouting map` });
    const defs = svgEl("defs");
    const markerAmber = svgEl("marker", { id: "arrowAmber", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" });
    markerAmber.appendChild(svgEl("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: "#F59E0B" }));
    defs.appendChild(markerAmber);
    const markerTeal = svgEl("marker", { id: "arrowTeal", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" });
    markerTeal.appendChild(svgEl("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: "#14B8A6" }));
    defs.appendChild(markerTeal);
    const blur = svgEl("filter", { id: "kdeBlur", x: "-20%", y: "-20%", width: "140%", height: "140%" });
    blur.appendChild(svgEl("feGaussianBlur", { stdDeviation: "14" }));
    defs.appendChild(blur);
    svg.appendChild(defs);

    // Architectural tactical grid background (zero Riot map image assets)
    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: W, height: H, fill: "#090E14" }));
    for (let i = 0; i <= 12; i += 1) {
      const pos = PAD + (i / 12) * inner;
      const stroke = i % 3 === 0 ? "#1F2B3A" : "#131C26";
      svg.appendChild(svgEl("line", { x1: pos, y1: PAD, x2: pos, y2: H - PAD, stroke, "stroke-width": 1 }));
      svg.appendChild(svgEl("line", { x1: PAD, y1: pos, x2: W - PAD, y2: pos, stroke, "stroke-width": 1 }));
    }

    // Playable blueprint corridors connecting official callout nodes in same super_region
    const callouts = (data.map_geometry && data.map_geometry.callouts) || [];
    const byRegion = {};
    for (const c of callouts) {
      const k = c.super_region || "Mid";
      if (!byRegion[k]) byRegion[k] = [];
      byRegion[k].push(c);
    }
    for (const [reg, nodes] of Object.entries(byRegion)) {
      if (nodes.length >= 2) {
        const cx = nodes.reduce((a, b) => a + b.u, 0) / nodes.length;
        const cy = nodes.reduce((a, b) => a + b.v, 0) / nodes.length;
        const zoneFill = reg === "A" ? "rgba(255,70,85,0.06)" : (reg === "B" ? "rgba(20,184,166,0.06)" : (reg === "C" ? "rgba(245,158,11,0.06)" : "rgba(148,163,184,0.04)"));
        const maxR = Math.max(0.08, ...nodes.map((n) => Math.hypot(n.u - cx, n.v - cy)));
        svg.appendChild(svgEl("circle", { cx: px(cx), cy: py(cy), r: maxR * inner * 0.92, fill: zoneFill, stroke: "#233041", "stroke-dasharray": "4 4", "stroke-width": 1.2 }));
        if (["A", "B", "C"].includes(reg)) {
          const siteLbl = svgEl("text", { x: px(cx), y: py(cy) - maxR * inner * 0.72, fill: "#475569", "font-family": "Space Grotesk, sans-serif", "font-size": 24, "font-weight": 700, "text-anchor": "middle" });
          siteLbl.textContent = `SITE ${reg}`;
          svg.appendChild(siteLbl);
        }
      }
      for (let i = 0; i < nodes.length; i += 1) {
        for (let j = i + 1; j < nodes.length; j += 1) {
          const d = Math.hypot(nodes[i].u - nodes[j].u, nodes[i].v - nodes[j].v);
          if (d < 0.24) {
            svg.appendChild(svgEl("line", {
              x1: px(nodes[i].u), y1: py(nodes[i].v), x2: px(nodes[j].u), y2: py(nodes[j].v),
              stroke: "#243244", "stroke-width": 16, "stroke-linecap": "round", opacity: 0.48,
            }));
          }
        }
      }
    }

    // Layer 1: Smooth Gaussian-blurred KDE Density Heatmap
    if (STATE.layers.kde && Array.isArray(data.utility.kde_grid) && data.utility.kde_grid.length > 0) {
      const grid = data.utility.kde_grid;
      const gsz = grid.length;
      const cell = inner / gsz;
      const heatG = svgEl("g", { filter: "url(#kdeBlur)", opacity: "0.9" });
      for (let r = 0; r < gsz; r += 1) {
        for (let c = 0; c < gsz; c += 1) {
          const val = grid[r][c];
          if (val < 0.16) continue;
          heatG.appendChild(svgEl("circle", {
            cx: PAD + (c + 0.5) * cell, cy: PAD + (r + 0.5) * cell, r: cell * 0.95,
            fill: heatColor(val),
          }));
        }
      }
      svg.appendChild(heatG);
    }

    // Layer 2: Callout Blueprint Nodes & Labels
    if (STATE.layers.callouts) {
      for (const c of callouts) {
        const cx = px(c.u);
        const cy = py(c.v);
        svg.appendChild(svgEl("rect", { x: cx - 3, y: cy - 3, width: 6, height: 6, fill: "#334155" }));
        const lbl = svgEl("text", { x: cx, y: cy + 13, fill: "#7C8FA6", "font-family": "JetBrains Mono, monospace", "font-size": 9.5, "text-anchor": "middle" });
        lbl.textContent = c.region || c.label;
        svg.appendChild(lbl);
      }
    }

    // Layer 3: Top-12 Utility Hotspot Bubbles + Aim Ray Vectors (collision-aware labels)
    const placedLabels = [];
    for (const cl of (data.utility.clusters || []).slice(0, 12)) {
      const cx = px(cl.u);
      const cy = py(cl.v);
      const isHi = STATE.highlightedCallout && STATE.highlightedCallout === cl.callout;
      const r = Math.max(9, Math.min(24, 7 + Math.sqrt(cl.rounds_with_cast) * 2.4));
      const color = cl.category === "PLACEABLE" ? "#F59E0B" : (cl.category === "RECON" ? "#14B8A6" : "#60A5FA");

      if (STATE.layers.rays && cl.aim_samples > 0 && Math.hypot(cl.mean_aim_du, cl.mean_aim_dv) > 0.05) {
        const ex = px(cl.u + cl.mean_aim_du * 0.095);
        const ey = py(cl.v + cl.mean_aim_dv * 0.095);
        svg.appendChild(svgEl("line", {
          x1: cx, y1: cy, x2: ex, y2: ey,
          stroke: cl.category === "PLACEABLE" ? "#F59E0B" : "#14B8A6",
          "stroke-width": isHi ? 3 : 2,
          "marker-end": cl.category === "PLACEABLE" ? "url(#arrowAmber)" : "url(#arrowTeal)",
          opacity: 0.92,
        }));
      }

      const circ = svgEl("circle", {
        cx, cy, r: isHi ? r + 4 : r,
        fill: color, "fill-opacity": isHi ? 0.62 : 0.36,
        stroke: isHi ? "#FFFFFF" : color, "stroke-width": isHi ? 2.5 : 1.7,
        class: "sv-pin",
      });
      circ.addEventListener("mouseenter", () => {
        showTooltip(`${cl.ability_name} (${cl.category}) @ ${cl.callout} · ${cl.rounds_with_cast}/${cl.total_rounds} rounds (${cl.rate_pct}%, Wilson LB ${cl.wilson_lb_pct}%) · ${cl.phase}`);
      });
      circ.addEventListener("mouseleave", () => showTooltip(""));
      svg.appendChild(circ);

      const collides = placedLabels.some(([lx, ly]) => Math.hypot(lx - cx, ly - cy) < 26);
      if (!collides || isHi) {
        placedLabels.push([cx, cy]);
        const pctLbl = svgEl("text", { x: cx, y: cy + 3.5, fill: "#FFFFFF", "font-family": "JetBrains Mono, monospace", "font-size": 9.5, "font-weight": 700, "text-anchor": "middle", "pointer-events": "none" });
        pctLbl.textContent = `${Math.round(cl.rate_pct)}%`;
        svg.appendChild(pctLbl);
      }
    }

    // Layer 4: Operator / Odin Angle Pins (Crimson square = 0-20s Aggro, Teal diamond = 20-40s+ Anchor)
    if (STATE.layers.ops) {
      for (const ap of (data.operator.angle_points || []).slice(0, 35)) {
        const ax = px(ap.u);
        const ay = py(ap.v);
        const aggro = ap.phase === "0-20s";
        const sz = Math.max(6, Math.min(11, 5 + ap.w));
        const pin = aggro
          ? svgEl("rect", { x: ax - sz / 2, y: ay - sz / 2, width: sz, height: sz, fill: "#FF4655", stroke: "#FFF", "stroke-width": 1.1, class: "sv-pin" })
          : svgEl("polygon", { points: `${ax},${ay - sz} ${ax + sz},${ay} ${ax},${ay + sz} ${ax - sz},${ay}`, fill: "#14B8A6", stroke: "#05110F", "stroke-width": 1.1, class: "sv-pin" });
        pin.addEventListener("mouseenter", () => {
          showTooltip(`${titleSlug(ap.weapon)} · ${ap.player} (${titleSlug(ap.agent)}) @ ${ap.callout} · ${ap.phase} (${ap.w} duels)`);
        });
        pin.addEventListener("mouseleave", () => showTooltip(""));
        svg.appendChild(pin);
      }
    }

    frame.insertBefore(svg, frame.firstChild);
  }

  function renderPhaseBars(util) {
    const wrap = document.getElementById("phaseBars");
    clear(wrap);
    const pt = util.phase_totals || { "0-20s": 0, "20-40s": 0, "40s+": 0 };
    const total = Object.values(pt).reduce((a, b) => a + b, 0);
    document.getElementById("phaseTotalMeta").textContent = `${total} casts`;
    for (const [label, fillCol] of [["0-20s", "#FF4655"], ["20-40s", "#14B8A6"], ["40s+", "#F59E0B"]]) {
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
    const op = data.operator;
    const boxes = [
      ["Top Wilson LB", lead ? `${lead.wilson_lb_pct}%` : "N/A", lead ? `${lead.rounds_with_cast}/${lead.total_rounds} rounds` : "No sample"],
      ["Op Buy Rate", op.buy_rate_pct !== null ? `${op.buy_rate_pct}%` : "N/A", `${op.weapon_rounds}/${op.total_rounds} rounds`],
      ["Glass Cannon", op.glass_cannon_pct !== null ? `${op.glass_cannon_pct}%` : "N/A", "armor <= 25 / <= 5100 cr"],
      ["Op First Blood", op.first_blood_win_pct !== null ? `${op.first_blood_win_pct}%` : "N/A", `${op.first_kills} FK / ${op.first_deaths} FD`],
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
      wrap.appendChild(el("div", "audit-row", "No utility clusters found for these filters. Try switching Map or Category."));
      return;
    }
    for (const cl of list) {
      const card = el("div", `intel-card cat-${cl.category}`);
      const top = el("div", "card-top");
      top.appendChild(el("span", "card-tag", `${cl.category} · ${cl.phase}`));
      top.appendChild(el("span", "card-ev", `${cl.rounds_with_cast}/${cl.total_rounds} (${cl.rate_pct}% | LB ${cl.wilson_lb_pct}%)`));
      card.appendChild(top);
      card.appendChild(el("div", "card-title", `${cl.ability_name} @ ${cl.callout} (${titleSlug(cl.side)})`));
      const who = cl.players && cl.players.length ? ` · ${cl.players.join(", ")}` : "";
      card.appendChild(el("div", "card-body", `${cl.team} · ${titleSlug(cl.agent)}${who}${cl.low_rate_1hz ? " [1Hz]" : " [5Hz]"}`));
      card.addEventListener("click", () => {
        STATE.highlightedCallout = STATE.highlightedCallout === cl.callout ? null : cl.callout;
        if (STATE.lastData) renderTacticalMap(STATE.lastData);
      });
      wrap.appendChild(card);
    }
  }

  function renderOperatorPane(op) {
    const sum = document.getElementById("operatorSummaryBox");
    clear(sum);
    sum.appendChild(el("div", "card-title", op.headline));
    const gcPct = op.glass_cannon_pct ?? 0;
    const meter = el("div", "op-meter");
    const mSvg = svgEl("svg", { viewBox: "0 0 100 10", preserveAspectRatio: "none", class: "sv-bar-svg" });
    if (gcPct > 0) mSvg.appendChild(svgEl("rect", { x: 0, y: 0, width: gcPct, height: 10, fill: "#FF4655" }));
    if (100 - gcPct > 0) mSvg.appendChild(svgEl("rect", { x: gcPct, y: 0, width: Math.max(0, 100 - gcPct), height: 10, fill: "#14B8A6" }));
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
      r.appendChild(el("span", "", `${tr.from} -> ${tr.to}`));
      r.appendChild(el("span", "card-ev", `${tr.count}x`));
      trWrap.appendChild(r);
    }
    if (!(op.top_transfers || []).length) {
      trWrap.appendChild(el("div", "audit-row", "No round-to-round weapon transfers detected."));
    }
  }

  function renderAntiStratPane(anti) {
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

  function renderAuditPane(data) {
    const box = document.getElementById("auditDetails");
    clear(box);
    const meta = (STATE.meta && STATE.meta.meta) || {};
    const rows = [
      ["Corpus Integrity", `${meta.valid_games_scanned || 0} valid finished games scanned from ${meta.series_scanned || 0} series (rolled-back & invalid sessions quarantined).`],
      ["Ability Supplement Join", `${meta.ability_casts_joined || 0} 3D casts joined via grid_event_id (${meta.quality_ok_pct ?? "--"}% quality=ok).`],
      ["Current Filter Quality", `${data.utility.total_casts || 0} casts across ${data.utility.total_clusters || 0} hotspots (${data.utility.quality_ok_pct ?? "N/A"}% ok).`],
      ["Coordinate Projection", "Cross-axis mapping u = game_y*xM + xS, v = game_x*yM + yS validated across all active VALORANT maps."],
      ["Sampling Caveats", (meta.caveats || []).join(" ")],
    ];
    for (const [k, v] of rows) {
      const r = el("div", "audit-row");
      r.appendChild(el("strong", "", k));
      r.appendChild(el("span", "", v));
      box.appendChild(r);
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
      ["mapSelect", "map"],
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
    bindSeg("weaponGroup", "weapon");

    for (const [id, key] of [
      ["toggleKde", "kde"],
      ["toggleRays", "rays"],
      ["toggleOps", "ops"],
      ["toggleCallouts", "callouts"],
    ]) {
      document.getElementById(id).addEventListener("change", (ev) => {
        STATE.layers[key] = ev.target.checked;
        if (STATE.lastData) renderTacticalMap(STATE.lastData);
      });
    }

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
      STATE.side = "ALL";
      STATE.phase = "ALL";
      STATE.category = "PLACEABLE";
      STATE.agent = "ALL";
      STATE.ability = "ALL";
      STATE.player = "ALL";
      STATE.weapon = "operator";
      STATE.highlightedCallout = null;
      document.getElementById("divisionSelect").value = "ALL";
      document.getElementById("teamSelect").value = "ALL";
      document.getElementById("categorySelect").value = "PLACEABLE";
      ["sideGroup", "phaseGroup"].forEach((gid) => {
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
