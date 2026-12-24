"""Thread-safe immutable loader over MIT-safe aggregate StrataVal JSON files."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from .spatial import CalloutNode, MapTransform

CORE_DIR = Path(__file__).resolve().parent


class StrataValStore:
    """Loads aggregate tactical datasets once into memory for sub-10ms filtering."""

    def __init__(self, core_dir: Path | None = None) -> None:
        self._dir = core_dir or CORE_DIR
        self._lock = threading.Lock()
        self.meta: dict[str, Any] = {}
        self.maps_raw: dict[str, Any] = {}
        self.transforms: dict[str, MapTransform] = {}
        self.utility_records: list[dict[str, Any]] = []
        self.operator_records: list[dict[str, Any]] = []
        self.reload()

    def reload(self) -> None:
        with self._lock:
            self.meta = self._load_json("agg_meta.json", default={})
            self.maps_raw = self._load_json("map_geometry.json", default={})
            self.utility_records = self._load_json("agg_utility.json", default=[])
            self.operator_records = self._load_json("agg_operator.json", default=[])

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

    def filter_options(self, team: str = "ALL", map_name: str = "ALL", division: str = "ALL") -> dict[str, Any]:
        """Return dynamically scoped teams, maps, agents, players, and abilities."""
        all_teams = sorted({r.get("team", "") for r in self.utility_records if r.get("team")})
        all_divisions = sorted({r.get("division", "") for r in self.utility_records if r.get("division")})
        all_maps = sorted({r.get("map", "") for r in self.utility_records if r.get("map")})

        agents: set[str] = set()
        players: set[str] = set()
        abilities: set[str] = set()
        for r in self.utility_records:
            if division != "ALL" and r.get("division") != division:
                continue
            if team != "ALL" and r.get("team") != team:
                continue
            if map_name != "ALL" and r.get("map") != map_name.lower():
                continue
            if r.get("agent"):
                agents.add(str(r["agent"]))
            if r.get("player"):
                players.add(str(r["player"]))
            if r.get("ability"):
                abilities.add(str(r["ability"]))

        # Featured tactical defaults: prioritize Cloud9, Cloud9 GC & top VCT opponents
        c9_first = [t for t in ("Cloud9", "Cloud9 GC") if t in all_teams]
        others = [t for t in all_teams if t not in c9_first]
        return {
            "teams": c9_first + others,
            "c9_teams": c9_first,
            "divisions": all_divisions,
            "maps": all_maps,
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
