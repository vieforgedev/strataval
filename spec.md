# StrataVal — Spec (v3.0)

## 1. Problem Statement
Cloud9 (VCT Americas) and Cloud9 GC (Game Changers NA) coaches spend hours manually scrubbing VODs to locate recurring opponent Sentinel utility setups (*Cypher Trapwires, Killjoy Turrets/Alarmbots, Vyse Shear/Razorvines, Chamber Trademarks*), Operator/Odin economy tendencies, post-plant site preferences, and self-scouting predictability leaks.

**StrataVal v3.0** transforms **all 817 valid GRID VALORANT series (`1,983` finished games, `1,336,610` joined 3D ability casts at `99.7%` `quality=ok`, `17` historical team aliases unified by GRID `team_id`, `109,403` between-round `in_grid=false` casts audited and filtered)** across VCT Americas, Masters, and Game Changers into an **evidence-locked, Daylight Architectural Scouting Board** (with `104×104` Marching Squares floorplans carved from `827,789` real GRID coordinates, 1-click VCT Dark toggle, and zero technical jargon on the coach surface).

## 2. Scope & Explicit Non-Goals
**In Scope (Core Pillars — v2.1):**
1. **Utility Placement, Win Lift, Velocity Lineup Tags & `±18°` Uncertainty Cones (`core/utility_engine.py`, `core/spatial.py`):**
   - Prioritize **Placeable** utility first (`Cypher`, `Killjoy`, `Vyse`, `Chamber`, `Deadlock`, `Sage`, `Veto`), followed by `Recon`, `Smoke`, `Stall`, `Flash`, `Mobility`.
   - Exact cross-axis projection (`u = game_y * xMultiplier + xScalarToAdd`, `v = game_x * yMultiplier + yScalarToAdd`) + **Andrew's Monotone Chain 2D Convex Hull** + **`ATK SPAWN` / `DEF SPAWN`** CAD map badges + O(N + G²) separable 2D binned Gaussian KDE + **advisory `±18°` throw uncertainty cones** for throwable utility (modeling directional spread honestly without claiming exact landing spots).
   - Supplement **`velocity`** (`||v_xy|| < 35 cm/s`) badges every hotspot as **`Set Lineup`**, **`Hybrid`**, or **`Reactive`**.
   - **Wilson 95% lower-bound ranking** + **Round Win Lift (`round_win_pct - baseline_win_pct`)** on every recurring hotspot.
2. **Shannon Entropy Predictability, Opponent JSD Comparison & Spike Plant / Retake Engine (`core/predictability_engine.py`):**
   - **Shannon Predictability Index (`0–100`)** flagging telegraphed setups (`BALANCED / MODERATE / CRITICAL`).
   - **Symmetric Base-2 Jensen-Shannon Divergence (`JSD ∈ [0, 1]`)** comparing any two teams' spatial callouts and round-clock timing side by side (`Compare` tab).
   - **Spike Plant Site Clustering** with Attacker Post-Plant Win% and Defender Retake Win%.
3. **Operator & Odin Tendency Profiler with Kill Sightlines & Agent Shifts (`core/operator_engine.py`):**
   - Buy/possession tracking at `round-ended-freezetime`, **Glass Cannon (`armor <= 25` or `<= 5,100 cr` Op / `< 3,900 cr` Odin) vs Full Buy**, **Sniper Kill Sightlines** (dashed shooter -> victim elimination vectors from paired GRID kill coordinates), **player-to-player & agent-to-agent weapon transfers**, First Blood opening-duel conversion, direct **`at <Callout>`** coach headlines, and **Aggressive (`0–20s`) vs Passive Anchor (`20–40s+`)** heatmaps.
4. **Self-Scouting (`Cloud9` & `Cloud9 GC`), 3-Bullet Timeout Checklist & Anti-Strat (`core/antistrat_engine.py`):**
   - 1-click **Self-Scout Cloud9**, **Self-Scout C9 GC**, and **Opponent Scout** modes with a **15-second 3-Bullet Stage Timeout Checklist** + SHA-256-hashed 1-page Markdown coach briefing (`/api/briefing.md`).
5. **Complete Category 1 Multi-Axis Filtering & CVD-Safe CAD UI (`server.py`, `web/`):**
   - Filter by **Division, Team (unified by GRID `team_id`), Compare Team, Map (`13` CAD blueprints), Patch (`31` patches), Team Composition Archetype (`5` archetypes), Side, Round Time Phase (`0–20s / 20–40s / 40s+`), Round Economy Tier (`Pistol / Eco-Half / Full Buy`), Utility Class, Agent (`29`), Specific Ability, Player (`347`), and Weapon (`Operator / Odin / Both`)**.
   - **WCAG AAA Colorblind-Safe (`CVD-Safe`)** toggle via CSS class (zero inline styles), zero XSS `innerHTML` sinks, `HardenedThreadingHTTPServer` (`10s` socket timeout, strict CSP, HSTS, NFKC+BiDi sanitization, `414`/`405` hardening).

**Explicit Non-Goals:**
- No chatbot/LLM prompt wrapper (pure deterministic visual coaching workbench).
- No committing raw GRID `.zst`/`.jsonl`/`meta/*.csv` files, raw `series_id`s, or Riot map/agent images.
- No claiming deterministic ability landing reconstruction (explicitly models **cast origin + aim ray + `±18°` uncertainty cone**).

## 3. Pre-Mortem (7 Failure Modes Locked in Production)
1. **Axis-Swap Coordinate Bug:** Locked exact cross-axis transform verified on all 13 maps (`[0..1]`).
2. **Pre-Round Buy-Phase Wrap Bug:** Explicitly tracks `in_freezetime` (`elapsed = 0.0 -> 0–20s`) and discards `in_postround` casts.
3. **Small-Sample Illusion (`3/3 = 100%`):** Ranked by **Wilson 95% lower bound** with explicit `k/n rounds`.
4. **Stratified Per-Team Data Starvation:** Stratified per-team quotas prevent Cloud9/C9 GC rows from starving rival teams (`Sentinels`, `G2`, `NRG`, `Shopify Rebellion Gold`, etc.).
5. **Non-Finite JSON Float Overflow (`1e9999`) & Negative Win Counts:** Strict `parse_constant` + `parse_float` finite checks and `[0, k]` clamped round wins prevent `NaN/Inf` or `Win Lift > 100%`.
6. **1Hz vs 5Hz Sampling & Rolled-Back Games:** Flags `low_rate_1hz`, quarantines `series-!started-game` / `session_valid == false`.
7. **XSS / Slowloris / Traversal / GRID Leak:** Zero `innerHTML`, `10s` timeout, double-encoded traversal block, zero-DNS-stall `address_string`, automated MIT clean-room fitness gate.

## 4. Measurable Acceptance Criteria
- 100% Python `stdlib` runtime (`0` pip runtime dependencies).
- Real offline aggregation across all **817 valid GRID VALORANT series (`1,983` finished games, `1,336,610` casts)**.
- `ruff check .` = 0, `mypy core/` = 0 (`8` core modules), `pytest -W error --cov=core --cov-fail-under=80` (**4,700+ scenarios including 2,200+ dedicated bad-case adversarial scenarios**, `92.57%` cov), `audit_test_suite.py` = `100/100`, **AST Mutation Score `95.5%` (`105/110` killed)** across all 5 core engines.
- Live Playwright 3-viewport proof (`1440x900`, `900x1024`, `390x844`): `0px` horizontal overflow, `0` console/CSP/HTTP errors.
