# ADR 0001 — StrataVal Pure-Stdlib Map-First Tactical Architecture

- **Status:** Accepted (`2026-12-24`)
- **Context:** Category 1 (VALORANT & Game Changers) requires an independent, substantially different project from any Category 2 LoL draft tool, zero raw GRID redistribution, and high-precision coaching visualizations of placeable utility + Operator economy.
- **Decision:**
  1. **Functional Core / Imperative Shell:** All spatial math (`core/spatial.py`), utility taxonomy & evidence ranking (`core/utility_engine.py`), Operator/Odin economy & transfer profiling (`core/operator_engine.py`), anti-strat & self-scouting engine (`core/antistrat_engine.py`), and hardened streaming reader (`core/zstd_reader.py`) are 100% Python `stdlib`, strictly typed (`mypy`), immutable dataclasses (`frozen=True, slots=True`).
  2. **Pure Geometric SVG Maps:** Compute normalized `[0..1] x [0..1]` positions via the exact cross-axis transform `(game_y * xMultiplier + xScalarToAdd, game_x * yMultiplier + yScalarToAdd)` and render geometric corridors/callout nodes purely in SVG (zero Riot copyright image assets bundled).
  3. **Zero-Leak MIT Aggregate Packaging:** Offline extractor streams all 857 `.jsonl.zst` series + 856 supplements in RAM outside the repository and emits compact aggregate JSON (`core/agg_meta.json`, `core/agg_utility.json`, `core/agg_operator.json`, `core/map_geometry.json`) with zero `series_id`s, zero raw event envelopes, and zero starter CSV copies.
  4. **STRIDE Hardening:** Parameterized API filters with strict allowlists, bounded payload/query sizes, zero `innerHTML` sinks in `web/app.js`, CSP/HSTS/X-Content-Type-Options headers, `10s` Slowloris socket timeout, and tamper-evident SHA-256 briefing ledger.
