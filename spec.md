# StrataVal — Spec (v1.0)

## 1. Problem Statement
Cloud9 (VCT Americas) and Cloud9 GC (Game Changers NA) coaches spend hours manually scrubbing VODs to locate recurring opponent Sentinel utility setups (*Cypher Trapwires, Killjoy Turrets/Alarmbots, Vyse Walls/Razorvines, Chamber Trademarks*), Operator/Odin economy tendencies, and self-scouting predictability leaks.

**StrataVal** converts compressed GRID VALORANT feeds (`val/*.jsonl.zst`) plus 3D cast/aim supplements (`val-ability-supplements/*.jsonl.zst`) into an **evidence-locked, map-first interactive Tactical Scouting Workbench** with zero technical jargon required.

## 2. Scope & Explicit Non-Goals
**In Scope (Core Pillars):**
1. **Utility Placement & Ability Analysis Engine (`core/utility_engine.py`):** Prioritize **Placeable** utility first (`Cypher`, `Killjoy`, `Vyse`, `Chamber`, `Deadlock`, `Sage`), followed by `Recon`, `Smoke`, `Stall`, `Flash`, `Mobility`. Compute 2D map projections (`game_y * xMultiplier + xScalarToAdd`, `game_x * yMultiplier + yScalarToAdd`), callout zone clustering, aim-ray direction summaries (from supplement `view` vectors), and **Wilson 95% lower-bound evidence headlines** (`k/n rounds, p%, LB`).
2. **Operator & Odin Tendency Profiler (`core/operator_engine.py`):** Track buy/possession frequency at `round-ended-freezetime`, **Glass Cannon (`armor <= 25` / light shield) vs Full Buy (`armor >= 50`)**, **round-to-round weapon transfers across players/agents**, First Blood opening duel conversion, and **Aggressive (`0–20s`) vs Passive Anchor (`20–40s+`)** heatmaps.
3. **Self-Scouting & Anti-Strat Engine (`core/antistrat_engine.py`):** Automatically audit **Cloud9 (VCT Americas, 45 valid games)** and **Cloud9 GC (Game Changers NA, 21 valid games)** for over-telegraphed setups and emit deterministic, data-backed counter-utility plans (*Sova Recon/Shock, Fade Haunt, KAY/O ZERO/POINT, Raze Paint Shells, Flash+Odin wall-bangs vs Glass Cannon Op*) + 1-click `.md` Coach Briefing export.
4. **Dynamic Multi-Axis Filtering:** Filter by Mode (`Opponent Scout`, `Self-Scout Cloud9`, `Self-Scout Cloud9 GC`), Team, Map (13 maps), Side (`All / Attack / Defense`), **Time Phase (`All / 0–20s / 20–40s / 40s+`)**, Utility Category, Agent, Player, Ability, Weapon (`Operator / Odin`), and Event Division (`VCT Americas / Masters / Game Changers`).
5. **Hardened Stdlib Server & Pure-SVG Tactical UI (`server.py`, `web/`):** Map-first 3-zone telestrator UI (`Filter Rail | Giant Pure-SVG Tactical Map | 4-View Intel Panel`), **WCAG 2.1 AA**, zero XSS sinks, `HardenedThreadingHTTPServer` (`10s` socket timeout, CSP, HSTS, `/health`).

**Explicit Non-Goals:**
- No chatbot/LLM prompt wrapper (pure deterministic visual coaching workbench).
- No committing raw GRID `.zst`/`.jsonl`/`meta/*.csv` files or Riot map/agent images.
- No claiming exact ability landing reconstruction (clearly labels **cast position + interpolated aim ray direction** per supplement README).

## 3. Pre-Mortem (5 Ways This Could Break in Production)
1. **Axis-Swap Coordinate Bug:** Plotting `game_x * xMultiplier` instead of `game_y * xMultiplier` rotates/mirrors every heatmap outside map bounds -> *Mitigation:* Locked exact cross-axis transform verified on all 13 maps with unit + property tests.
2. **Small-Sample Illusion (3/3 = 100%):** Raw percentages mislead coaches -> *Mitigation:* Always rank and badge by **Wilson 95% lower bound** and show explicit `k/n rounds`.
3. **1Hz vs 5Hz Supplement Precision Drift:** VCT Americas 2025 feeds sample movement at 1Hz instead of 5Hz -> *Mitigation:* Surface `sample_rate_hz` quality badges and weight `quality="ok"` separately from `gap_exceeded`.
4. **Abandoned/Rolled-Back Maps & Multi-Session Files:** `series-!started-game` or `valid: false` series corrupt counts -> *Mitigation:* Quarantine rolled-back `game_id`s, process feed sessions independently, and require `session_valid == True`.
5. **XSS / Slowloris / GRID Redistribution Leak:** Unsafe `innerHTML`, unbounded HTTP sockets, or stray `.zst`/`.csv` files in Git -> *Mitigation:* Zero `innerHTML` AST fitness test, `10s` socket timeout, `pre_push_check.py` leak guard.

## 4. Measurable Acceptance Criteria
- 100% Python `stdlib` runtime (`0` pip runtime dependencies).
- Real offline aggregation across valid GRID VALORANT series (`val/` + `val-ability-supplements/`), committed strictly as MIT-safe aggregate JSON + clean-room sample.
- `ruff check .` = 0, `mypy core/` = 0, `pytest -W error --cov=core --cov-fail-under=80` with **2,000+ deterministic test scenarios**, `audit_test_suite.py` = `100/100`, **AST Mutation Score >= 85%**.
- Live Playwright 3-viewport proof (`1440x900`, `900x1024`, `390x844`): `0px` horizontal overflow, `0` console/page/HTTP errors.
