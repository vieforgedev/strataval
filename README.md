# StrataVal v2.1 — VALORANT & Game Changers CAD Tactical Map Workbench

> **Category 1 Submission (VALORANT Tactical Scouting, Utility Placement, Predictability & Operator Profiler)** for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**.
>
> - **Independent Project Notice:** Completely distinct architecture, brand, codebase, and map-first CAD telestrator UI from any Category 2 draft tool.
> - **Live HTTPS Demo:** https://strataval.onrender.com
> - **Public Demo Video (< 2 min):** https://youtu.be/x3LEKq3WWD8 *(Full HD 1080p walkthrough, 1:45, Kokoro-82M Apache 2.0 narration)*
> - **AI-Powered Workflow Story:** [AI_SHOWCASE.md](AI_SHOWCASE.md)

**StrataVal v2.1** transforms **all 817 valid GRID VALORANT series (`1,983` finished games, `1,336,610` joined 3D ability casts at `99.7%` `quality=ok`)** across **7 pro & Game Changers circuits** (*VCT Americas, Masters, GC Championship, Game Changers NA/EMEA/SA/APAC*) — unified strictly by **GRID `team_id`** (`17` historical team aliases merged via `meta/teams.csv`, duplicate `Shopify Rebellion Gold` IDs disambiguated by season, `109,403` between-round `in_grid=false` casts filtered) — into an instant, coach-friendly **pure-SVG CAD Tactical Map Telestrator** with **100% Python standard library** at runtime and **zero raw GRID files or copyrighted Riot images committed**.

## Core Capabilities (v2.1)

1. **Utility Placement, Win Lift, Velocity Lineup Tags & `±18°` Throw Cones (`core/utility_engine.py`, `core/spatial.py`)**
   - Strictly prioritizes **Placeable utility** (*Cypher Trapwires/Spycams/Cages, Killjoy Turrets/Alarmbots/Nanoswarms/Lockdown, Vyse Shear/Arc Rose/Razorvine, Chamber Trademark/Rendezvous, Deadlock Mesh/Sensors, Sage Barrier, Veto Interceptor*), followed by **Recon, Smokes, Reactive Stall, Flashes, and Mobility**.
   - Exact **cross-axis VALORANT coordinate projection** (`u = game_y * xMultiplier + xScalarToAdd`, `v = game_x * yMultiplier + yScalarToAdd`) + **Andrew's Monotone Chain 2D Convex Hull** + **`ATK SPAWN` / `DEF SPAWN`** badges + **O(N + G²) separable 2D Gaussian KDE** across all **13 CAD map blueprints**.
   - Exploits supplement **`velocity`** (`||v_xy|| < 35 cm/s`) to badge hotspots as **`Set Lineup`**, **`Hybrid`**, or **`Reactive`**, and plots **aim-ray arrows + advisory `±18°` throw uncertainty cones** (honestly modeling directional spread without inventing landing coordinates).
   - Ranks every tendency by **95% Wilson Score Lower Bound** paired with **Round Win Lift (`round_win_pct - baseline_win_pct`)**.
2. **Operator & Odin Sniper Profiler with Kill Sightlines & Agent Shifts (`core/operator_engine.py`)**
   - Plots **Sniper Kill Sightlines** (dashed shooter -> victim elimination vectors from 100% paired GRID kill coordinates) alongside **Aggressive (`0–20s`)** vs **Passive Anchor (`20–40s+`)** pins.
   - Surfaces direct coach headlines pinpointing exact hold zones (*"Cloud9's primary Operator player (OXY) holds angles at C Site: 33% of engagements in 0–20s (6/18) vs 17% in 20–40s across 30/140 tracked rounds on Haven."*).
   - Separates **Glass Cannon (`armor <= 25` or `<= 5,100 cr` Op / `< 3,900 cr` Odin)** from **Full Buy**, tracks **First Blood (`FK/FD`)** rates, and logs **player-to-player & agent-to-agent weapon shifts** across **2,373 stratified rows**.
3. **Shannon Entropy Predictability, Opponent JSD Comparison & Spike Plant / Retake Engine (`core/predictability_engine.py`)**
   - **Shannon Predictability Index (`0–100`)** flags telegraphed setups (`BALANCED / MODERATE / CRITICAL`).
   - **Symmetric Base-2 Jensen-Shannon Divergence (`Compare` tab, `JSD ∈ [0, 1]`)** compares any two teams side by side (e.g., *Cloud9 vs Sentinels on Haven Defense: Callout JSD `0.39`, biggest gap `-48.9%` at C Site*).
   - **Spike Plant & Retake Clustering** (`4,000` records) maps **Attacker Post-Plant Win%** and **Defender Retake Win%**.
4. **Self-Scouting (`Cloud9` & `Cloud9 GC`), 3-Bullet Timeout Checklist & `CVD-Safe` Accessibility**
   - 1-click **Scout Opponent**, **Self-Scout Cloud9**, and **Self-Scout C9 GC** modes, **15-second 3-Bullet Stage Timeout Checklist**, and **SHA-256-hashed Markdown Briefing** (`/api/briefing.md`).
   - Complete **14-axis dynamic filtering** (**Division, Team unified by `team_id`, Compare Team, Map `13`, Patch `31`, Composition Archetype `5`, Side, Round Time Phase, Economy Tier `Pistol / Eco-Half / Full Buy`, Utility Class, Agent `29`, Specific Ability, Player `347`, Weapon**) + **WCAG AAA `CVD-Safe`** toggle.

## Quick Start

```bash
python server.py --host 127.0.0.1 --port 8098
# Open http://127.0.0.1:8098
```

## Verification Gates (7-Tier Non-Hallucinatory QA)

```bash
python scripts/pre_push_check.py       # ruff=0, mypy=0/8, 47/47 pytest (4,700+ scenarios incl. 2,200+ bad cases, 92.57% cov)
python scripts/verify_ui_3viewports.py # 1440x900, 900x1024, 390x844 — 0px overflow, 0 CSP/console errors
# Test-suite hygiene: 100/100 | AST Mutation Score: 95.5% (105/110 killed across all 5 core engines; 5 equivalent)
```

## License & Legal Notice

Codebase released under the [MIT License](LICENSE). **Zero raw GRID data, `.zst` feeds, `series.csv`, `meta/*.csv`, raw `series_id`s, or copyrighted Riot Games images are committed to this repository.** Only compact MIT-safe stratified aggregate statistics and pure numeric map callout geometries are included. Demo video voiceover synthesized locally with **Kokoro-82M (`Apache 2.0` open-source local TTS, voice `af_heart`)**.

> StrataVal isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
