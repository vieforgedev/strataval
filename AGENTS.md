# AGENTS.md — StrataVal (Category 1: VALORANT & Game Changers Tactical Scouting)

## Architecture & Strict Boundaries
- **Stack:** 100% Python standard library (`core/`, `server.py`) + vanilla HTML/CSS/SVG/JS (`web/`). Zero third-party runtime packages.
- **UI Identity:** Tactical Slate + Radianite Crimson + Defuser Teal map-first coaching telestrator (independent architecture, layout, visual system, and codebase).
- **GRID Clean-Room Firewall:** NEVER commit `.zst`, `.jsonl`, `series.csv`, `meta/*.csv`, raw `series_id`, or `stl-hackathon-2026-grid-starter/` to Git. Only MIT-safe aggregate statistics, anonymized callout clusters, and synthetic clean-room sample records belong in `data/`.
- **No Fabricated Data:** Unobserved metrics render strictly as `N/A` with explicit sample sizes (`k/n`) and Wilson lower bounds. Always check `session_valid == True` and discard rolled-back `!started-game` attempts.
- **Riot Asset Rule:** Zero bundled Riot map images or agent portraits. All 13 tactical maps render geometrically from pure SVG coordinates and callout nodes.

## Verification Gates
- `python scripts/pre_push_check.py` (ruff + security `S`, mypy `core/`, pytest `-W error` with coverage >= 80%)
- `python scripts/verify_ui_3viewports.py` (1440x900, 900x1024, 390x844 — 0px overflow, 0 console/HTTP errors)
- `audit_test_suite.py` = 100/100 and `ast_mutation_runner.py` >= 85% across `core/` engines
- Anti-cheat fitness rules: zero `assert True`, zero `xfail`, zero `innerHTML` XSS sinks, zero raw GRID files.
