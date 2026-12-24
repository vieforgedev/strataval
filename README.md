# StrataVal v2.0 — VALORANT & Game Changers CAD Tactical Map Workbench

> **Category 1 Submission (VALORANT Tactical Scouting, Utility Placement, Predictability & Operator Profiler)** for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**.
>
> - **Independent Project Notice:** Completely distinct architecture, brand, codebase, and map-first CAD telestrator UI from any Category 2 draft tool.
> - **Live HTTPS Demo:** https://strataval.onrender.com
> - **Public Demo Video (< 2 min):** https://youtu.be/Tsk8YG56iTY *(Full HD 1080p walkthrough, 1:37, Kokoro-82M Apache 2.0 narration)*
> - **AI-Powered Workflow Story:** [AI_SHOWCASE.md](AI_SHOWCASE.md)

**StrataVal v2.0** transforms **all 817 valid GRID VALORANT series (`1,983` finished games, `1,336,610` joined 3D ability casts at `99.7%` `quality=ok`)** across **7 pro & Game Changers circuits** (*VCT Americas, Masters, GC Championship, Game Changers NA/EMEA/SA/APAC*) into an instant, coach-friendly **pure-SVG CAD Tactical Map Telestrator** — zero raw GRID files committed, zero copyrighted Riot map imagery bundled, and **100% Python standard library** at runtime.

## Core Capabilities (v2.0)

1. **Utility Placement, Round Win Lift & `±18°` Uncertainty Cones (`core/utility_engine.py`, `core/spatial.py`)**
   - Strictly prioritizes **Placeable utility** (*Cypher Trapwires/Spycams/Cages, Killjoy Turrets/Alarmbots/Nanoswarms/Lockdown, Vyse Shear/Arc Rose/Razorvine, Chamber Trademark/Rendezvous, Deadlock Mesh/Sensors, Sage Barrier, Veto Interceptor*), followed by **Recon, Smokes, Reactive Stall, Flashes, and Mobility**.
   - Applies the exact **cross-axis VALORANT coordinate projection** (`u = game_y * xMultiplier + xScalarToAdd`, `v = game_x * yMultiplier + yScalarToAdd`) + **O(N + G²) separable 2D Gaussian KDE** across all **13 CAD map blueprints**.
   - Plots **directional aim-ray arrows** plus **advisory `±18°` throw uncertainty cones** for throwable utilities (`Recon / Smoke / Stall / Flash`) — modeling spread honestly rather than pretending GRID logs final landing coordinates.
   - Ranks every tendency by **95% Wilson Score Lower Bound** paired with **Round Win Lift (`round_win_pct - baseline_win_pct`)**, e.g.: *"Cloud9 casts Spycam at C Site in 92% of Defender rounds (12/13 rounds, Wilson LB 67%, Win Lift +18.6%)"*.
2. **Shannon Entropy Predictability, Opponent JSD Comparison & Spike Plant / Retake Engine (`core/predictability_engine.py`)**
   - **Shannon Predictability Index (`0–100`)** quantifies how telegraphed a team's utility distribution is (`BALANCED / MODERATE / CRITICAL`).
   - **Symmetric Base-2 Jensen-Shannon Divergence (`Compare` tab, `JSD ∈ [0, 1]`)** compares any two teams side by side on spatial zones and round-clock timing (e.g., *Cloud9 vs Sentinels on Haven Defense: Callout JSD `0.39`, biggest gap `-48.9%` at C Site*).
   - **Spike Plant Site Clustering** maps `player-completed-plantBomb` locations (`4,000` aggregated plant/retake records) with **Attacker Post-Plant Win%** and **Defender Retake Win%**.
3. **Operator & Odin Tendency Profiler (`core/operator_engine.py`)**
   - Tracks weapon possession from `round-ended-freezetime` inventory snapshots across **2,424 stratified player/map/side/patch/comp rows**.
   - Separates **Glass Cannon (`armor <= 25` or `<= 5,100 cr` Op / `< 3,900 cr` Odin)** from **Full Buy** rounds, mapping **Aggressive (`0–20s`)** vs **Passive Anchor (`20–40s+`)** sniper pins, **First Blood (`FK/FD`)** rates, and **round-to-round weapon transfers**.
4. **Self-Scouting (`Cloud9` & `Cloud9 GC`), 3-Bullet Timeout Checklist & Anti-Strat (`core/antistrat_engine.py`)**
   - 1-click header modes for **Scout Opponent**, **Self-Scout Cloud9** (*VCT Americas*), and **Self-Scout C9 GC** (*Game Changers NA*).
   - Surfaces a **15-second 3-Bullet Stage Timeout Checklist**, concrete counter-utility prescriptions, and a **SHA-256-hashed 1-page Markdown Briefing** (`/api/briefing.md`).
5. **Complete Multi-Axis Filtering & WCAG AAA `CVD-Safe` Accessibility**
   - Filter by **Division (`7`), Team (`56` stratified flagship teams), Compare Team, Map (`13`), Patch (`31` Riot patches), Team Composition Archetype (`5`), Side, Round Time Phase (`0–20s / 20–40s / 40s+`), Round Economy Tier (`Pistol / Eco-Half / Full Buy`), Utility Class, Agent (`29`), Specific Ability, Player (`336`), and Weapon (`Operator / Odin / Both`)**.
   - Includes a 1-click **`CVD-Safe`** Okabe-Ito colorblind-safe palette toggle (pure CSS custom properties, zero inline styles, zero `innerHTML` XSS sinks).

## Architecture (100% Python Stdlib · Zero Runtime Dependencies)

- `core/spatial.py` — Cross-axis minimap projection, word-boundary callout labeling, aim-ray vectors, `±18°` throw uncertainty cones, flat Euclidean clustering, O(N + G²) separable 2D KDE.
- `core/utility_engine.py` — Placeable-first taxonomy, Wilson 95% intervals, Round Win Lift, multi-axis filter engine (`patch`, `comp`, `eco_tier`).
- `core/predictability_engine.py` — Shannon Predictability Index (`0–100`), symmetric base-2 Jensen-Shannon Divergence (`JSD`), Spike Plant & Retake clustering.
- `core/operator_engine.py` — Glass Cannon vs Full Buy tiers, weapon transfer graph, phase timing & First Blood conversion.
- `core/antistrat_engine.py` — Opponent anti-strat, Cloud9/GC self-scout auditor, 3-Bullet Timeout Checklist & SHA-256 Markdown briefing.
- `core/zstd_reader.py` — Hardened 3-tier `.jsonl.zst` streaming reader (`16 MiB` line-bomb cap, strict `parse_constant` + `parse_float` finite float guards).
- `core/data_store.py` & `server.py` — O(1) map/team indexed aggregate store + `HardenedThreadingHTTPServer` (`10s` socket timeout, zero-DNS-stall logging, NFKC+BiDi sanitization, strict CSP with zero `'unsafe-inline'`, HSTS, `414`/`405` hardening, `/health`).
- `web/` — Slate + Crimson/Teal (plus `CVD-Safe` Orange/Cobalt) CAD tactical telestrator UI (`0px` overflow across desktop/tablet/mobile).

## Quick Start

```bash
python server.py --host 127.0.0.1 --port 8098
# Open http://127.0.0.1:8098
```

## Verification Gates (7-Tier Non-Hallucinatory QA)

```bash
python scripts/pre_push_check.py       # ruff=0, mypy=0/8, 47/47 pytest (4,600+ scenarios incl. 2,200+ bad cases, 92.1% cov)
python scripts/verify_ui_3viewports.py # 1440x900, 900x1024, 390x844 — 0px overflow, 0 CSP/console errors
# Test-suite hygiene: 100/100 | AST Mutation Score: 94.5% (104/110 killed across all 5 core engines; 6 equivalent)
```

## License & Legal Notice

Codebase released under the [MIT License](LICENSE). **Zero raw GRID data, `.zst` feeds, `series.csv`, `meta/*.csv`, raw `series_id`s, or copyrighted Riot Games images are committed to this repository.** Only compact MIT-safe stratified aggregate statistics and pure numeric map callout geometries are included. Demo video voiceover synthesized locally with **Kokoro-82M (`Apache 2.0` open-source local TTS, voice `af_heart`)**.

> StrataVal isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
