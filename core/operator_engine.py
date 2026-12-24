"""Operator & Odin economy, transfer, phase-timing & First Blood profiling engine."""

from __future__ import annotations

from typing import Any

from .utility_engine import wilson_interval

GLASS_CANNON_ARMOR_MAX = 25
FULL_BUY_ARMOR_MIN = 50
AGGRESSIVE_PHASE = "0-20s"
PASSIVE_PHASES = ("20-40s", "40s+")
SUPPORTED_WEAPONS = ("operator", "odin")


def classify_buy_tier(armor: int, loadout_value: int, weapon: str = "operator") -> str:
    """Classify an Operator/Odin purchase as Glass Cannon (light/no shield) vs Full Buy."""
    w = weapon.lower()
    if w == "odin":
        if armor <= GLASS_CANNON_ARMOR_MAX or loadout_value < 3900:
            return "glass_cannon"
        return "full_buy"
    # Operator base cost is 4,700 cr; <= 5,100 cr or light/no armor (<=25) signals Glass Cannon
    if armor <= GLASS_CANNON_ARMOR_MAX or loadout_value <= 5100:
        return "glass_cannon"
    if armor >= FULL_BUY_ARMOR_MIN:
        return "full_buy"
    return "light_shield"


def summarize_operator_profile(
    records: list[dict[str, Any]],
    *,
    weapon: str = "operator",
    team: str = "ALL",
    map_name: str = "ALL",
    side: str = "ALL",
    player: str = "ALL",
    agent: str = "ALL",
    division: str = "ALL",
    patch: str = "ALL",
    comp: str = "ALL",
) -> dict[str, Any]:
    """Filter aggregate Operator/Odin telemetry rows and build coach-ready sniper evidence."""
    w_key = weapon.lower().strip()
    if w_key not in ("all", "operator", "odin"):
        w_key = "operator"

    filtered: list[dict[str, Any]] = []
    for rec in records:
        if w_key != "all" and rec.get("weapon", "").lower() != w_key:
            continue
        if team != "ALL" and rec.get("team") != team:
            continue
        if map_name != "ALL" and rec.get("map") != map_name.lower():
            continue
        if side != "ALL" and rec.get("side") != side.lower():
            continue
        if player != "ALL" and rec.get("player") != player:
            continue
        if agent != "ALL" and rec.get("agent") != agent.lower():
            continue
        if division != "ALL" and rec.get("division") != division:
            continue
        if patch != "ALL" and rec.get("patch", "unknown") != patch:
            continue
        if comp != "ALL" and rec.get("comp", "") != comp:
            continue
        filtered.append(rec)

    total_rounds = sum(int(r.get("total_rounds", 0)) for r in filtered)
    weapon_rounds = sum(int(r.get("weapon_rounds", 0)) for r in filtered)
    glass_rounds = sum(int(r.get("glass_cannon_rounds", 0)) for r in filtered)
    full_rounds = sum(int(r.get("full_buy_rounds", 0)) for r in filtered)
    kills = sum(int(r.get("kills", 0)) for r in filtered)
    first_kills = sum(int(r.get("first_kills", 0)) for r in filtered)
    first_deaths = sum(int(r.get("first_deaths", 0)) for r in filtered)
    transfers_out = sum(int(r.get("transfers_out", 0)) for r in filtered)

    phase_counts = {"0-20s": 0, "20-40s": 0, "40s+": 0}
    by_player: dict[str, dict[str, Any]] = {}
    by_agent: dict[str, int] = {}
    angle_points: list[dict[str, Any]] = []
    transfer_edges: dict[tuple[str, str], int] = {}

    for rec in filtered:
        pc = rec.get("phase_counts") or {}
        for k in phase_counts:
            phase_counts[k] += int(pc.get(k, 0))
        pl = str(rec.get("player") or "Unknown")
        ag = str(rec.get("agent") or "unknown")
        wr = int(rec.get("weapon_rounds", 0))
        entry = by_player.setdefault(
            pl,
            {
                "player": pl,
                "agent": ag,
                "team": str(rec.get("team") or ""),
                "weapon_rounds": 0,
                "glass_cannon_rounds": 0,
                "kills": 0,
                "first_kills": 0,
                "first_deaths": 0,
                "early_0_20s": 0,
                "late_20p": 0,
            },
        )
        entry["weapon_rounds"] += wr
        entry["glass_cannon_rounds"] += int(rec.get("glass_cannon_rounds", 0))
        entry["kills"] += int(rec.get("kills", 0))
        entry["first_kills"] += int(rec.get("first_kills", 0))
        entry["first_deaths"] += int(rec.get("first_deaths", 0))
        entry["early_0_20s"] += int(pc.get("0-20s", 0))
        entry["late_20p"] += int(pc.get("20-40s", 0)) + int(pc.get("40s+", 0))
        by_agent[ag] = by_agent.get(ag, 0) + wr

        for pt in rec.get("angle_clusters") or []:
            angle_points.append(
                {
                    "u": pt["u"],
                    "v": pt["v"],
                    "w": pt.get("w", 1),
                    "phase": pt.get("phase", "20-40s"),
                    "callout": pt.get("callout", "Map Zone"),
                    "player": pl,
                    "agent": ag,
                    "weapon": rec.get("weapon", w_key),
                }
            )
        for edge in rec.get("transfers") or []:
            key = (str(edge.get("from", "")), str(edge.get("to", "")))
            if key[0] and key[1] and key[0] != key[1]:
                transfer_edges[key] = transfer_edges.get(key, 0) + int(edge.get("count", 0))

    phase_total = sum(phase_counts.values())
    buy_rate, buy_lb, buy_ub = wilson_interval(weapon_rounds, max(1, total_rounds)) if total_rounds > 0 else (0.0, 0.0, 0.0)
    gc_rate, gc_lb, _ = wilson_interval(glass_rounds, max(1, weapon_rounds)) if weapon_rounds > 0 else (0.0, 0.0, 0.0)
    early_rate, early_lb, _ = wilson_interval(phase_counts["0-20s"], max(1, phase_total)) if phase_total > 0 else (0.0, 0.0, 0.0)
    passive_total = phase_counts["20-40s"] + phase_counts["40s+"]
    passive_rate = (passive_total / phase_total) if phase_total > 0 else 0.0

    duel_total = first_kills + first_deaths
    fb_rate = (first_kills / duel_total) if duel_total > 0 else None

    top_players = sorted(by_player.values(), key=lambda x: (-x["weapon_rounds"], -x["kills"], x["player"]))[:8]
    for tp in top_players:
        ptot = tp["early_0_20s"] + tp["late_20p"]
        tp["early_pct"] = round(100.0 * tp["early_0_20s"] / ptot, 1) if ptot > 0 else None
        tp["glass_pct"] = round(100.0 * tp["glass_cannon_rounds"] / tp["weapon_rounds"], 1) if tp["weapon_rounds"] > 0 else None

    top_transfers = [
        {"from": src, "to": dst, "count": cnt}
        for (src, dst), cnt in sorted(transfer_edges.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    ]

    headline = _build_operator_headline(
        team=team,
        map_name=map_name,
        weapon=w_key,
        weapon_rounds=weapon_rounds,
        total_rounds=total_rounds,
        top_players=top_players,
        early_rate=early_rate,
        phase_counts=phase_counts,
        phase_total=phase_total,
    )

    return {
        "weapon": w_key,
        "weapon_rounds": weapon_rounds,
        "total_rounds": total_rounds,
        "buy_rate_pct": round(buy_rate * 100.0, 1) if total_rounds > 0 else None,
        "buy_wilson_lb_pct": round(buy_lb * 100.0, 1) if total_rounds > 0 else None,
        "buy_wilson_ub_pct": round(buy_ub * 100.0, 1) if total_rounds > 0 else None,
        "glass_cannon_rounds": glass_rounds,
        "full_buy_rounds": full_rounds,
        "glass_cannon_pct": round(gc_rate * 100.0, 1) if weapon_rounds > 0 else None,
        "glass_cannon_lb_pct": round(gc_lb * 100.0, 1) if weapon_rounds > 0 else None,
        "kills": kills,
        "first_kills": first_kills,
        "first_deaths": first_deaths,
        "first_blood_win_pct": round(fb_rate * 100.0, 1) if fb_rate is not None else None,
        "phase_counts": phase_counts,
        "phase_total": phase_total,
        "aggressive_0_20s_pct": round(early_rate * 100.0, 1) if phase_total > 0 else None,
        "aggressive_lb_pct": round(early_lb * 100.0, 1) if phase_total > 0 else None,
        "passive_20p_pct": round(passive_rate * 100.0, 1) if phase_total > 0 else None,
        "transfers_out": transfers_out,
        "top_transfers": top_transfers,
        "top_players": top_players,
        "by_agent": dict(sorted(by_agent.items(), key=lambda kv: (-kv[1], kv[0]))),
        "angle_points": angle_points[:80],
        "headline": headline,
    }


def _build_operator_headline(
    *,
    team: str,
    map_name: str,
    weapon: str,
    weapon_rounds: int,
    total_rounds: int,
    top_players: list[dict[str, Any]],
    early_rate: float,
    phase_counts: dict[str, int],
    phase_total: int,
) -> str:
    w_label = "Operator" if weapon == "operator" else ("Odin" if weapon == "odin" else "Operator/Odin")
    scope = f"{team}" if team != "ALL" else "Field"
    loc = f" on {map_name.title()}" if map_name != "ALL" else ""
    if weapon_rounds == 0 or total_rounds == 0:
        return f"No verified {w_label} rounds recorded for {scope}{loc} under the active filters."
    lead = top_players[0]["player"] if top_players else scope
    if phase_total > 0:
        mid_pct = round(100.0 * phase_counts["20-40s"] / phase_total)
        early_pct = round(early_rate * 100.0)
        return (
            f"{scope}'s primary {w_label} player ({lead}) takes {early_pct}% of engagements "
            f"in 0–20s ({phase_counts['0-20s']}/{phase_total}) vs {mid_pct}% in 20–40s "
            f"across {weapon_rounds}/{total_rounds} tracked rounds{loc}."
        )
    pct = round(100.0 * weapon_rounds / total_rounds, 1)
    return f"{scope} fields {w_label} in {pct}% ({weapon_rounds}/{total_rounds}) of tracked rounds{loc}, led by {lead}."
