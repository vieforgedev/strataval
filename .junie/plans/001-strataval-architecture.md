# Plan 001 — StrataVal v1.0 End-to-End Tactical Workbench

1. **Slice 1 — Offline Full-Corpus Aggregation (Outside Repo):** Stream all valid `val/` + `val-ability-supplements/` series with `zstd.exe`, quarantine rolled-back games and `valid=false` sessions, join `grid_event_id` for 3D position + aim vector, aggregate Placeable/Recon/Smoke/Stall/Flash utility clusters + Operator/Odin economy/transfers/angles + Cloud9 & Cloud9 GC self-scouting metrics.
2. **Slice 2 — Pure-Stdlib Core Engines (`core/`):**
   - `spatial.py` (cross-axis transform, nearest callout classifier, KDE grid density, Euclidean clustering, aim-ray endpoint projection)
   - `utility_engine.py` (ability taxonomy with Placeable priority, Wilson 95% interval, dynamic multi-axis filtering, evidence headline generator)
   - `operator_engine.py` (Glass Cannon `armor <= 25` vs Full Buy, weapon transfer graph, phase split `0–20s / 20–40s / 40s+`, First Blood conversion)
   - `antistrat_engine.py` (Cloud9 & Cloud9 GC Self-Scout predictability audit, counter-utility anti-strat generator, 1-page `.md` briefing export + SHA-256 digest)
   - `zstd_reader.py` (3-tier streaming reader with `16 MiB` decompression-bomb cap)
   - `data_store.py` (thread-safe immutable loader over aggregate MIT-safe JSON + optional local `STL_DATA_DIR` live probe).
3. **Slice 3 — Hardened Stdlib Server & Tactical Map UI (`server.py`, `web/`):** Slate + Crimson/Teal telestrator workbench, giant pure-SVG interactive map with KDE contours, aim-ray arrows, callout bubbles, Op/Odin phase pins, bottom round-clock histogram, keyboard WCAG 2.1 AA, zero XSS.
4. **Slice 4 — Verification, Mutation Hardening & Delivery:** 2,000+ deterministic scenarios (`pytest -W error`), `audit_test_suite=100/100`, `ast_mutation>=85%`, 3-viewport Playwright proof, PyCharm `.run/` + `AI_SHOWCASE.md`, GitHub MIT push, Render HTTPS deploy, Kokoro-82M (`af_heart`, Apache 2.0) 1080p YouTube demo, Devpost Category 1 draft ready.
