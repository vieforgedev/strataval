# Junie Plan 002 — StrataVal v2.0 Full-Corpus Tactical Upgrade & Adversarial Hardening

## Objective
Upgrade StrataVal from v1.0 (329 series) to **v2.0** across **all 817 valid GRID VALORANT series (`1,983` finished games, `1,336,610` joined 3D casts)**, closing every gap identified by 5-wave Saturated Deep Research (`V01–V18`) while keeping 100% Python `stdlib` runtime, zero raw GRID leaks, and zero CSP/console errors.

## Planned Modules & Contracts
1. **Predictability, JSD Comparison & Spike Plant Engine (`core/predictability_engine.py`):**
   - `shannon_predictability_index(counts)` -> normalized `0–100` predictability score, `entropy_bits`, `max_bits`, tier (`BALANCED / MODERATE / CRITICAL`).
   - `jensen_shannon_divergence(P, Q)` -> symmetric base-2 JSD strictly in `[0.0, 1.0]`.
   - `compare_teams_jsd(...)` -> cross-team spatial & phase divergence (`callout_jsd`, `phase_jsd`, top divergent callouts).
   - `summarize_spike_plants(...)` -> Site Plant Clustering, Attacker Post-Plant Win%, Defender Retake Win%.
2. **Spatial & Utility v2.0 Extensions (`core/spatial.py`, `core/utility_engine.py`, `core/operator_engine.py`):**
   - `infer_uncertainty_cone` (`±18°` advisory throw cone for `RECON / SMOKE / STALL / FLASH`).
   - Exact O(N + G^2) separable 2D binned Gaussian KDE for sub-10ms live latency on 1,983-game corpora.
   - `patch`, `comp` (composition archetype), `eco_tier` (`pistol / eco_half / full_buy`), and `round_win_pct / baseline_win_pct / win_lift_pct` per cluster.
3. **15-Second Stage Timeout Briefing (`core/antistrat_engine.py`):**
   - Emit 3-bullet `timeout_checklist` in JSON and Markdown `/api/briefing.md`.
4. **Hardening & Adversarial Proof (`server.py`, `core/zstd_reader.py`, `tests/test_adversarial_2200_bad_cases.py`):**
   - Strict `parse_constant` + `parse_float` finite guards (rejecting `NaN`, `Infinity`, `1e9999`).
   - NFKC + BiDi/zero-width stripping, double-encoded path traversal blocking, CRLF-safe headers, `MAX_QUERY_LEN=2048` (`414`), `POST/PUT/DELETE/PATCH` (`405`), zero-DNS-stall `address_string`.
   - Dedicated **2,200+ bad-case adversarial suite** (11 failure families × 200 scenarios).
5. **CAD Floorplan & CVD-Safe UI (`web/index.html`, `web/styles.css`, `web/app.js`):**
   - Semantic CAD floorplan layers (`#layer-cad-grid`, `#layer-corridors`, `#layer-sites`, `#layer-kde`, `#layer-cones`, `#layer-plants`, `#layer-utility`, `#layer-ops`, `#layer-callouts`).
   - WCAG AAA Colorblind-Safe (`CVD-Safe`) palette toggle via CSS class `body.cvd-safe` (zero inline styles).
   - 5th Intel tab `Compare (JSD)` + `3-Bullet Timeout Checklist` + `Win Lift` chips.

## Verification Gates
- `ruff check .` = 0, `mypy core/` = 0 (8 files)
- `pytest -W error --cov=core --cov-fail-under=80` (4,600+ scenarios, including 2,200+ adversarial bad cases)
- `audit_test_suite.py` = `100/100`
- `ast_mutation_runner.py` across 5 core engines >= `85%` (target `90%+`)
- `verify_ui_3viewports.py` (`1440x900`, `900x1024`, `390x844`): `0px` overflow, `0` console/CSP/HTTP errors
