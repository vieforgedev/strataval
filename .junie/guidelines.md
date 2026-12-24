# Junie & JetBrains Air Guidelines — StrataVal

1. Keep `core/` and `server.py` **100% Python standard library** (no third-party runtime imports).
2. Always use the **cross-axis VALORANT minimap projection**: `u = game_y * xMultiplier + xScalarToAdd`, `v = game_x * yMultiplier + yScalarToAdd`.
3. Never use raw percentages alone for scouting headlines — always report **`k/n rounds (p%, 95% Wilson LB)`**.
4. Never insert dynamic strings into DOM HTML (`innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`) — use `document.createElement` + `textContent` and SVG `createElementNS`.
5. Never commit `.zst`, `.jsonl`, `series.csv`, `meta/*.csv`, raw `series_id`s, or Riot copyright image files.
6. Run `python scripts/pre_push_check.py` before every commit; never weaken tests (`assert True`, `xfail`, `@skip`).
