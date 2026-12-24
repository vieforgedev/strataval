"""Thread-safe immutable loader & O(1) map/team indexer over MIT-safe aggregate StrataVal JSON files."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from .spatial import CalloutNode, MapTransform

CORE_DIR = Path(__file__).resolve().parent


class StrataValStore:
    """Loads aggregate tactical datasets once and pre-indexes by map/team for sub-5ms queries."""

    def __init__(self, core_dir: Path | None = None) -> None:
        self._dir = core_dir or CORE_DIR
        self._lock = threading.Lock()
        self.meta: dict[str, Any] = {}
        self.maps_raw: dict[str, Any] = {}
        self.transforms: dict[str, MapTransform] = {}
        self.utility_records: list[dict[str, Any]] = []
        self.operator_records: list[dict[str, Any]] = []
        self.plant_records: list[dict[str, Any]] = []
        self._util_by_map: dict[str, list[dict[str, Any]]] = {}
        self._util_by_team: dict[str, list[dict[str, Any]]] = {}
        self._op_by_map: dict[str, list[dict[str, Any]]] = {}
        self._op_by_team: dict[str, list[dict[str, Any]]] = {}
        self._plant_by_map: dict[str, list[dict[str, Any]]] = {}
        self._global_opts: dict[str, list[str]] = {}
        self.reload()

    def reload(self) -> None:
        with self._lock:
            self.meta = self._load_json("agg_meta.json", default={})
            self.maps_raw = self._load_json("map_geometry.json", default={})
            self.utility_records = self._load_json("agg_utility.json", default=[])
            self.operator_records = self._load_json("agg_operator.json", default=[])
            self.plant_records = self._load_json("agg_plants.json", default=[])

            self._util_by_map = {}
            self._util_by_team = {}
            all_teams: set[str] = set()
            all_divs: set[str] = set()
            all_maps: set[str] = set()
            all_patches: set[str] = set()
            all_comps: set[str] = set()
            for r in self.utility_records:
                mp = str(r.get("map") or "").lower()
                tm = str(r.get("team") or "")
                dv = str(r.get("division") or "")
                pt = str(r.get("patch") or "")
                cp = str(r.get("comp") or "")
                if mp:
                    self._util_by_map.setdefault(mp, []).append(r)
                    all_maps.add(mp)
                if tm:
                    self._util_by_team.setdefault(tm, []).append(r)
                    all_teams.add(tm)
                if dv:
                    all_divs.add(dv)
                if pt and pt != "unknown":
                    all_patches.add(pt)
                if cp:
                    all_comps.add(cp)

            self._op_by_map = {}
            self._op_by_team = {}
            for r in self.operator_records:
                mp = str(r.get("map") or "").lower()
                tm = str(r.get("team") or "")
                if mp:
                    self._op_by_map.setdefault(mp, []).append(r)
                if tm:
                    self._op_by_team.setdefault(tm, []).append(r)

            self._plant_by_map = {}
            for r in self.plant_records:
                mp = str(r.get("map") or "").lower()
                if mp:
                    self._plant_by_map.setdefault(mp, []).append(r)

            c9_first: list[str] = [t for t in ("Cloud9", "Cloud9 GC") if t in all_teams]
            others = sorted(t for t in all_teams if t not in c9_first)
            self._global_opts = {
                "teams": c9_first + others,
                "c9_teams": c9_first,
                "divisions": sorted(all_divs),
                "maps": sorted(all_maps),
                "patches": sorted(all_patches, reverse=True),
                "comps": sorted(all_comps),
                "eco_tiers": ["pistol", "eco_half", "full_buy"],
            }

            transforms: dict[str, MapTransform] = {}
            for m_key, cfg in self.maps_raw.items():
                nodes = tuple(
                    CalloutNode(
                        region=str(c.get("region") or ""),
                        super_region=str(c.get("super_region") or ""),
                        game_x=0.0,
                        game_y=0.0,
                        u=float(c.get("u", 0.5)),
                        v=float(c.get("v", 0.5)),
                    )
                    for c in (cfg.get("callouts") or [])
                )
                transforms[m_key] = MapTransform(
                    name=m_key,
                    x_multiplier=float(cfg.get("x_multiplier", 7e-5)),
                    y_multiplier=float(cfg.get("y_multiplier", -7e-5)),
                    x_scalar_to_add=float(cfg.get("x_scalar_to_add", 0.5)),
                    y_scalar_to_add=float(cfg.get("y_scalar_to_add", 0.5)),
                    callouts=nodes,
                )
            self.transforms = transforms

    def _load_json(self, filename: str, default: Any) -> Any:
        p = self._dir / filename
        if not p.is_file():
            return default
        return json.loads(p.read_text(encoding="utf-8"))

    def slice_utility(self, map_name: str = "ALL", team: str = "ALL") -> list[dict[str, Any]]:
        """Return the smallest pre-indexed utility slice matching map and/or team."""
        by_team = self._util_by_team.get(team, []) if team != "ALL" else None
        by_map = self._util_by_map.get(map_name.lower(), []) if map_name != "ALL" else None
        if by_team is not None and by_map is not None:
            return by_team if len(by_team) <= len(by_map) else by_map
        if by_team is not None:
            return by_team
        if by_map is not None:
            return by_map
        return self.utility_records

    def slice_operator(self, map_name: str = "ALL", team: str = "ALL") -> list[dict[str, Any]]:
        by_team = self._op_by_team.get(team, []) if team != "ALL" else None
        by_map = self._op_by_map.get(map_name.lower(), []) if map_name != "ALL" else None
        if by_team is not None and by_map is not None:
            return by_team if len(by_team) <= len(by_map) else by_map
        if by_team is not None:
            return by_team
        if by_map is not None:
            return by_map
        return self.operator_records

    def slice_plants(self, map_name: str = "ALL") -> list[dict[str, Any]]:
        if map_name != "ALL":
            return self._plant_by_map.get(map_name.lower(), [])
        return self.plant_records

    def filter_options(self, team: str = "ALL", map_name: str = "ALL", division: str = "ALL") -> dict[str, Any]:
        """Return dynamically scoped teams, maps, patches, comps, agents, players, and abilities."""
        scoped = self.slice_utility(map_name=map_name, team=team)
        agents: set[str] = set()
        players: set[str] = set()
        abilities: set[str] = set()
        mp_l = map_name.lower() if map_name != "ALL" else "ALL"
        for r in scoped:
            if division != "ALL" and r.get("division") != division:
                continue
            if team != "ALL" and r.get("team") != team:
                continue
            if mp_l != "ALL" and r.get("map") != mp_l:
                continue
            if r.get("agent"):
                agents.add(str(r["agent"]))
            if r.get("player"):
                players.add(str(r["player"]))
            if r.get("ability"):
                abilities.add(str(r["ability"]))

        return {
            **self._global_opts,
            "agents": sorted(agents),
            "players": sorted(players),
            "abilities": sorted(abilities),
        }

    def get_map_geometry(self, map_name: str) -> dict[str, Any]:
        key = map_name.lower().strip()
        if key in self.maps_raw:
            return dict(self.maps_raw[key])
        if "ascent" in self.maps_raw:
            return dict(self.maps_raw["ascent"])
        return {"display_name": map_name.title(), "callouts": []}
