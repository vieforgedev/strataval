# StrataVal — VALORANT & Game Changers Tactical Map Workbench

> **Category 1 Submission (VALORANT Tactical Scouting, Utility Placement & Operator Profiler)** for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**.
>
> - **Independent Project Notice:** Completely distinct architecture, brand, codebase, and map-first telestrator UI from any Category 2 draft tool.
> - **Live HTTPS Demo:** https://strataval.onrender.com
> - **Public Demo Video (< 2 min):** https://youtu.be/LPHR4GzoUTI *(Full HD 1080p walkthrough, 1:31, Kokoro-82M Apache 2.0 narration)*
> - **AI-Powered Workflow Story:** [AI_SHOWCASE.md](AI_SHOWCASE.md)

**StrataVal** turns **329 flagship GRID VALORANT series (`812` valid finished games, `562,460` joined 3D ability casts at `99.6%` `quality=ok`)** across **VCT Americas**, **Masters Toronto**, **Game Changers NA**, and **Game Changers Championship** into an instant, coach-friendly **pure-SVG Tactical Map Telestrator** — zero raw GRID files committed, zero copyrighted Riot map imagery bundled, and **100% Python standard library** at runtime.

## Core Capabilities

1. **Utility Placement & Ability Analysis Engine (`core/utility_engine.py`, `core/spatial.py`)**
   - Strictly prioritizes **Placeable utility** (*Cypher Trapwires/Spycams/Cages, Killjoy Turrets/Alarmbots/Nanoswarms/Lockdown, Vyse Shear/Arc Rose/Razorvine, Chamber Trademark/Rendezvous, Deadlock Mesh/Sensors, Sage Barrier, Veto Interceptor*), followed by **Recon, Smokes, Reactive Stall, Flashes, and Mobility**.
   - Applies the exact **cross-axis VALORANT coordinate projection** (`u = game_y * xMultiplier + xScalarToAdd`, `v = game_x * yMultiplier + yScalarToAdd`) — verified inside `[0..1] x [0..1]` across active maps, preventing the classic 90-degree mirror bug.
   - Plots **Gaussian KDE cast heatmaps** + **directional aim-ray arrows** from `val-ability-supplements` `interpolated.view` (honestly noting GRID records *caster position + aim ray*, NOT final landing spot).
   - Ranks every tendency by **95% Wilson Score Lower Bound** so small-sample outliers (`3/3`) never falsely outrank verified habits (`35/40`), surfacing direct coaching headlines: *"`Team` casts `Ability` at `Callout` in `p%` of `Side` rounds (`k/n` rounds, Wilson LB `lb%`)"*.
2. **Operator & Odin Tendency Profiler (`core/operator_engine.py`)**
   - Tracks weapon possession from `round-ended-freezetime` inventory snapshots across **1,491 aggregated player/map/side rows**.
   - Separates **Glass Cannon (`armor <= 25` or `<= 5,100 cr` Op / `< 3,900 cr` Odin)** from **Full Buy** rounds.
   - Maps **Aggressive (`0–20s`)** crimson angle pins vs **Passive Anchor (`20–40s+`)** teal diamond pins, **First Blood (`FK/FD`)** opening-duel conversion, and **round-to-round weapon transfers** between players and agents.
3. **Self-Scouting (`Cloud9` & `Cloud9 GC`) & Anti-Strat Counterplay (`core/antistrat_engine.py`)**
   - 1-click header modes for **Scout Opponent**, **Self-Scout Cloud9** (*VCT Americas*), and **Self-Scout C9 GC** (*Game Changers NA*).
   - Automatically flags predictable setups & Glass Cannon Op timings, pairs them with concrete counter-utility plans (*Sova Shock/Recon, Fade Haunt, KAY/O ZERO/POINT, Raze Paint Shells, Flash+Odin spam*), and exports a **SHA-256-hashed 1-page Markdown Briefing** (`/api/briefing.md`).
4. **Dynamic Multi-Axis Filtering & Honest Data Audit**
   - Filter by **Division/Circuit, Team (`77` teams), Map (`13` blueprints), Side, Round Time Phase (`0–20s / 20–40s / 40s+`), Utility Class, Agent (`29` agents), Specific Ability, Player (`387` players), and Weapon (`Operator / Odin / Both`)**.
   - Explicitly flags **`1 Hz` vs `5 Hz`** movement supplement series and quarantines rolled-back `series-!started-game` attempts and `valid: false` sessions.

## Architecture (100% Python Stdlib · Zero Runtime Dependencies)

- `core/spatial.py` — Cross-axis minimap projection, word-boundary callout labeling, aim-ray vectors, flat Euclidean clustering, Gaussian KDE grid.
- `core/utility_engine.py` — Placeable-first taxonomy, Wilson 95% intervals, multi-axis filter engine.
- `core/operator_engine.py` — Glass Cannon vs Full Buy tiers, weapon transfer graph, phase timing & First Blood conversion.
- `core/antistrat_engine.py` — Opponent anti-strat & Cloud9/GC self-scout auditor + Markdown briefing + SHA-256 integrity hash.
- `core/zstd_reader.py` — Hardened 3-tier `.jsonl.zst` streaming reader with `16 MiB` decompression-bomb cap.
- `core/data_store.py` & `server.py` — Thread-safe aggregate loader + `HardenedThreadingHTTPServer` (`10s` socket timeout, strict CSP with zero `'unsafe-inline'`, HSTS, `/health`).
- `web/` — Slate + Crimson/Teal tactical telestrator UI (pure SVG maps, **zero `innerHTML` XSS sinks**, WCAG 2.1 AA, responsive `0px` overflow across desktop/tablet/mobile).

## Quick Start

```bash
python server.py --host 127.0.0.1 --port 8098
# Open http://127.0.0.1:8098
```

## Verification Gates

```bash
python scripts/pre_push_check.py       # ruff=0, mypy=0/7, 35/35 pytest (2,410+ scenarios, 88.31% cov)
python scripts/verify_ui_3viewports.py # 1440x900, 900x1024, 390x844 — 0px overflow, 0 CSP/console errors
# Test-suite hygiene: 100/100 | AST Mutation Score: 100.0% (88/88 killed across 4 core engines)
```

## License & Legal Notice

Codebase released under the [MIT License](LICENSE). **Zero raw GRID data, `.zst` feeds, `series.csv`, `meta/*.csv`, raw `series_id`s, or copyrighted Riot Games images are committed to this repository.** Only compact MIT-safe aggregate statistics and pure numeric map callout geometries are included. Demo video voiceover synthesized locally with **Kokoro-82M (`Apache 2.0` open-source local TTS, voice `af_heart`)**.

> StrataVal isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
