"""Utility placement taxonomy, Wilson confidence scoring & dynamic multi-axis scouting engine."""

from __future__ import annotations

import math
from typing import Any

from .spatial import compute_kde_grid

# Priority ordering strictly matches Category 1 scouting rubric:
# 1. Placeable (highest priority) -> 2. Recon -> 3. Smoke -> 4. Stall -> 5. Flash -> 6. Mobility/Other
CATEGORY_PRIORITY: dict[str, int] = {
    "PLACEABLE": 1,
    "RECON": 2,
    "SMOKE": 3,
    "STALL": 4,
    "FLASH": 5,
    "MOBILITY": 6,
    "OTHER": 7,
}

CATEGORY_LABELS: dict[str, str] = {
    "PLACEABLE": "Placeable Utility",
    "RECON": "Recon / Info",
    "SMOKE": "Smokes / Vision Block",
    "STALL": "Reactive Stall / Molly",
    "FLASH": "Flashes / Blinds",
    "MOBILITY": "Mobility / Entry",
    "OTHER": "Utility / Ultimate",
}

ABILITY_CATEGORY_MAP: dict[str, str] = {
    # Placeable (Cypher, Killjoy, Vyse, Chamber, Deadlock, Sage, Veto)
    "trapwire": "PLACEABLE",
    "spycam": "PLACEABLE",
    "cyber-cage": "PLACEABLE",
    "turret": "PLACEABLE",
    "alarmbot": "PLACEABLE",
    "nanoswarm": "PLACEABLE",
    "shear": "PLACEABLE",
    "arc-rose": "PLACEABLE",
    "razorvine": "PLACEABLE",
    "trademark": "PLACEABLE",
    "rendezvous": "PLACEABLE",
    "sonic-sensor": "PLACEABLE",
    "barrier-mesh": "PLACEABLE",
    "barrier-orb": "PLACEABLE",
    "interceptor": "PLACEABLE",
    "lockdown": "PLACEABLE",
    # Recon
    "recon-bolt": "RECON",
    "owl-drone": "RECON",
    "haunt": "RECON",
    "prowler": "RECON",
    "trailblazer": "RECON",
    "zero/point": "RECON",
    "zero-point": "RECON",
    "stealth-drone": "RECON",
    "dizzy": "RECON",
    "wingman": "RECON",
    "boom-bot": "RECON",
    "fakeout": "RECON",
    "seekers": "RECON",
    # Smokes / Vision Block
    "dark-cover": "SMOKE",
    "toxic-screen": "SMOKE",
    "poison-cloud": "SMOKE",
    "sky-smoke": "SMOKE",
    "nebula": "SMOKE",
    "nebula-dissipate": "SMOKE",
    "stars": "SMOKE",
    "ruse": "SMOKE",
    "high-tide": "SMOKE",
    "cascade": "SMOKE",
    "cove": "SMOKE",
    "cloudburst": "SMOKE",
    "blaze": "SMOKE",
    "fast-lane": "SMOKE",
    "contingency": "SMOKE",
    "harmonize": "SMOKE",
    # Reactive Stall / Molly / Damage
    "snake-bite": "STALL",
    "incendiary": "STALL",
    "slow-orb": "STALL",
    "mosh-pit": "STALL",
    "aftershock": "STALL",
    "frag/ment": "STALL",
    "frag-ment": "STALL",
    "hot-hands": "STALL",
    "paint-shells": "STALL",
    "shock-bolt": "STALL",
    "seize": "STALL",
    "gravnet": "STALL",
    "gravity-well": "STALL",
    "nova-pulse": "STALL",
    "fault-line": "STALL",
    "guided-salvo": "STALL",
    "special-delivery": "STALL",
    "meddle": "STALL",
    "undercut": "STALL",
    "saturate": "STALL",
    "chokehold": "STALL",
    "m-pulse": "STALL",
    # Flash / Blind
    "paranoia": "FLASH",
    "guiding-light": "FLASH",
    "flashpoint": "FLASH",
    "curveball": "FLASH",
    "blindside": "FLASH",
    "flash/drive": "FLASH",
    "flash-drive": "FLASH",
    "leer": "FLASH",
    # Mobility / Entry
    "tailwind": "MOBILITY",
    "updraft": "MOBILITY",
    "blast-pack": "MOBILITY",
    "high-gear": "MOBILITY",
    "relay-bolt": "MOBILITY",
    "gatecrash": "MOBILITY",
    "shrouded-step": "MOBILITY",
    "lightspeed": "MOBILITY",
    "light-speed": "MOBILITY",
    "refract": "MOBILITY",
    "crosscut": "MOBILITY",
    "waveform": "MOBILITY",
    "dismiss": "MOBILITY",
    "devour": "MOBILITY",
}

Z_95 = 1.959963984540054


def normalize_ability_id(ability: str) -> str:
    """Normalize GRID ability slug to lowercase kebab format."""
    return ability.strip().lower().replace("_", "-").replace(" ", "-")


def classify_ability(ability: str) -> str:
    """Map an ability slug to its tactical scouting category (Placeable prioritized first)."""
    slug = normalize_ability_id(ability)
    if slug in ABILITY_CATEGORY_MAP:
        return ABILITY_CATEGORY_MAP[slug]
    if any(tok in slug for tok in ("trap", "wire", "turret", "alarm", "cage", "cam", "mesh", "sensor", "shear", "mark", "vine", "swarm")):
        return "PLACEABLE"
    if any(tok in slug for tok in ("recon", "drone", "haunt", "prowler", "trail")):
        return "RECON"
    if any(tok in slug for tok in ("smoke", "cloud", "screen", "cover", "nebula", "ruse", "tide", "cove")):
        return "SMOKE"
    if any(tok in slug for tok in ("molly", "bite", "slow", "shock", "frag", "paint", "incend", "well", "salvo")):
        return "STALL"
    if any(tok in slug for tok in ("flash", "blind", "paranoia", "curve", "leer")):
        return "FLASH"
    if any(tok in slug for tok in ("dash", "pack", "gear", "step", "crash", "drift", "lightspeed")):
        return "MOBILITY"
    return "OTHER"


def display_ability_name(ability: str) -> str:
    """Human-friendly display name for a GRID ability slug."""
    cleaned = ability.strip().replace("-", " ").replace("_", " ")
    return cleaned.title() if cleaned else "Unknown Utility"


def wilson_interval(successes: int, total: int, z: float = Z_95) -> tuple[float, float, float]:
    """Compute (point_estimate, lower_bound, upper_bound) strictly inside [0.0, 1.0]."""
    if total <= 0:
        return 0.0, 0.0, 0.0
    k = max(0, min(successes, total))
    n = float(total)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    spread = (z / denom) * math.sqrt((p * (1.0 - p) / n) + (z2 / (4.0 * n * n)))
    lo = 0.0 if k == 0 else min(p, max(0.0, center - spread))
    hi = 1.0 if k == total else max(p, min(1.0, center + spread))
    return p, lo, hi


def query_utility_insights(
    records: list[dict[str, Any]],
    *,
    team: str = "ALL",
    map_name: str = "ALL",
    side: str = "ALL",
    phase: str = "ALL",
    category: str = "ALL",
    agent: str = "ALL",
    player: str = "ALL",
    ability: str = "ALL",
    division: str = "ALL",
    patch: str = "ALL",
    comp: str = "ALL",
    eco_tier: str = "ALL",
    grid_size: int = 24,
    bandwidth: float = 0.075,
    top_n: int = 18,
) -> dict[str, Any]:
    """Filter aggregate utility clusters and return ranked Wilson-scored evidence, Win Lift & KDE."""
    cat_key = category.upper().strip()
    map_key = map_name.lower().strip() if map_name != "ALL" else "ALL"
    side_key = side.lower().strip() if side != "ALL" else "ALL"
    ab_key = normalize_ability_id(ability) if ability != "ALL" else "ALL"
    ag_key = agent.lower().strip() if agent != "ALL" else "ALL"
    eco_key = eco_tier.lower().strip() if eco_tier != "ALL" else "ALL"

    matched: list[dict[str, Any]] = []
    phase_totals = {"0-20s": 0, "20-40s": 0, "40s+": 0}
    cat_counts: dict[str, int] = dict.fromkeys(CATEGORY_PRIORITY, 0)

    for rec in records:
        if team != "ALL" and rec.get("team") != team:
            continue
        if map_key != "ALL" and rec.get("map", "").lower() != map_key:
            continue
        if side_key != "ALL" and rec.get("side", "").lower() != side_key:
            continue
        if division != "ALL" and rec.get("division") != division:
            continue
        if patch != "ALL" and rec.get("patch", "unknown") != patch:
            continue
        if comp != "ALL" and rec.get("comp", "") != comp:
            continue
        if eco_key != "ALL" and rec.get("eco_tier", "full_buy").lower() != eco_key:
            continue
        if ag_key != "ALL" and rec.get("agent", "").lower() != ag_key:
            continue
        if player != "ALL" and rec.get("player") != player:
            continue
        rec_ab = normalize_ability_id(str(rec.get("ability") or ""))
        if ab_key != "ALL" and rec_ab != ab_key:
            continue
        rec_cat = str(rec.get("category") or classify_ability(rec_ab)).upper()
        cat_counts[rec_cat] = cat_counts.get(rec_cat, 0) + int(rec.get("casts", 0))
        if cat_key != "ALL" and rec_cat != cat_key:
            continue
        rec_phase = str(rec.get("phase") or "0-20s")
        phase_totals[rec_phase] = phase_totals.get(rec_phase, 0) + int(rec.get("casts", 0))
        if phase != "ALL" and rec_phase != phase:
            continue
        matched.append(rec)

    # Aggregate matched rows by (team, map, side, ability, callout, phase) for sharp coaching cards
    grouped: dict[tuple[str, str, str, str, str, str], dict[str, Any]] = {}
    kde_points: list[tuple[float, float]] = []
    callout_dist: dict[str, int] = {}
    total_casts = 0
    total_rounds_pool = 0
    ok_quality_casts = 0

    for rec in matched:
        casts = max(0, int(rec.get("casts", 0)))
        r_seen = max(0, int(rec.get("rounds_with_cast", casts)))
        r_tot = max(r_seen, int(rec.get("total_rounds", r_seen)))
        r_wins = max(0, min(r_seen, int(rec.get("round_wins", 0))))
        t_wins = max(0, min(r_tot, int(rec.get("team_round_wins", 0))))
        ok_q = max(0, min(casts, int(rec.get("quality_ok_casts", casts))))
        total_casts += casts
        ok_quality_casts += ok_q
        total_rounds_pool += r_tot
        co_lbl = str(rec.get("callout") or "Map Zone")
        callout_dist[co_lbl] = callout_dist.get(co_lbl, 0) + casts

        u = float(rec.get("u", 0.5))
        v = float(rec.get("v", 0.5))
        kde_points.append((u, v))

        ab_slug = normalize_ability_id(str(rec.get("ability") or ""))
        rec_cat = str(rec.get("category") or classify_ability(ab_slug)).upper()
        key = (
            str(rec.get("team") or ""),
            str(rec.get("map") or ""),
            str(rec.get("side") or ""),
            ab_slug,
            str(rec.get("callout") or "Map Zone"),
            str(rec.get("phase") or "0-20s"),
        )
        g = grouped.setdefault(
            key,
            {
                "team": key[0],
                "map": key[1],
                "side": key[2],
                "ability": ab_slug,
                "ability_name": display_ability_name(ab_slug),
                "category": rec_cat,
                "priority": CATEGORY_PRIORITY.get(rec_cat, 7),
                "callout": key[4],
                "phase": key[5],
                "agent": str(rec.get("agent") or ""),
                "players": set(),
                "casts": 0,
                "rounds_with_cast": 0,
                "total_rounds": 0,
                "round_wins": 0,
                "team_round_wins": 0,
                "has_win_data": False,
                "stationary_casts": 0,
                "has_vel_data": False,
                "su": 0.0,
                "sv": 0.0,
                "sdu": 0.0,
                "sdv": 0.0,
                "aim_w": 0,
                "low_rate_1hz": False,
            },
        )
        g["casts"] += casts
        g["rounds_with_cast"] += r_seen
        g["total_rounds"] += r_tot
        if "round_wins" in rec and "team_round_wins" in rec:
            g["round_wins"] += r_wins
            g["team_round_wins"] += t_wins
            g["has_win_data"] = True
        if "stationary_casts" in rec:
            g["stationary_casts"] += max(0, min(casts, int(rec.get("stationary_casts", 0))))
            g["has_vel_data"] = True
        g["su"] += u * casts
        g["sv"] += v * casts
        du = float(rec.get("mean_aim_du", 0.0))
        dv = float(rec.get("mean_aim_dv", 0.0))
        aim_w = int(rec.get("aim_samples", 0))
        if aim_w > 0 and math.hypot(du, dv) > 1e-6:
            g["sdu"] += du * aim_w
            g["sdv"] += dv * aim_w
            g["aim_w"] += aim_w
        if rec.get("player"):
            g["players"].add(str(rec["player"]))
        if rec.get("low_rate_1hz"):
            g["low_rate_1hz"] = True

    cards: list[dict[str, Any]] = []
    for g in grouped.values():
        denom_rounds = max(1, g["total_rounds"])
        k_rounds = min(g["rounds_with_cast"], denom_rounds)
        p_hat, lo, hi = wilson_interval(k_rounds, denom_rounds)
        w = max(1, g["casts"])
        cu = g["su"] / w
        cv = g["sv"] / w
        adu, adv = 0.0, 0.0
        if g["aim_w"] > 0:
            rx = g["sdu"] / g["aim_w"]
            ry = g["sdv"] / g["aim_w"]
            rn = math.hypot(rx, ry)
            if rn > 1e-6:
                adu, adv = rx / rn, ry / rn
        players_sorted = sorted(g["players"])
        win_pct: float | None = None
        baseline_win_pct: float | None = None
        win_lift_pct: float | None = None
        if g["has_win_data"] and k_rounds > 0 and denom_rounds > 0:
            win_pct = round(100.0 * g["round_wins"] / k_rounds, 1)
            baseline_win_pct = round(100.0 * g["team_round_wins"] / denom_rounds, 1)
            win_lift_pct = round(win_pct - baseline_win_pct, 1)
        set_lineup_pct: float | None = None
        cast_style = "Unclassified"
        if g["has_vel_data"] and g["casts"] > 0:
            set_lineup_pct = round(100.0 * g["stationary_casts"] / g["casts"], 1)
            cast_style = "Set Lineup" if set_lineup_pct >= 60.0 else ("Reactive" if set_lineup_pct <= 30.0 else "Hybrid")
        lift_suffix = f", Win Lift {win_lift_pct:+.1f}%" if win_lift_pct is not None else ""
        headline = (
            f"{g['team']} casts {g['ability_name']} at {g['callout']} in "
            f"{round(p_hat * 100)}% of {g['side'].title()} rounds "
            f"({k_rounds}/{denom_rounds} rounds, Wilson LB {round(lo * 100)}%{lift_suffix})"
        )
        cards.append(
            {
                "team": g["team"],
                "map": g["map"],
                "side": g["side"],
                "ability": g["ability"],
                "ability_name": g["ability_name"],
                "category": g["category"],
                "category_label": CATEGORY_LABELS.get(g["category"], g["category"]),
                "priority": g["priority"],
                "callout": g["callout"],
                "phase": g["phase"],
                "agent": g["agent"],
                "players": players_sorted[:4],
                "casts": g["casts"],
                "rounds_with_cast": k_rounds,
                "total_rounds": denom_rounds,
                "rate_pct": round(p_hat * 100.0, 1),
                "wilson_lb_pct": round(lo * 100.0, 1),
                "wilson_ub_pct": round(hi * 100.0, 1),
                "round_win_pct": win_pct,
                "baseline_win_pct": baseline_win_pct,
                "win_lift_pct": win_lift_pct,
                "set_lineup_pct": set_lineup_pct,
                "cast_style": cast_style,
                "u": round(cu, 4),
                "v": round(cv, 4),
                "mean_aim_du": round(adu, 4),
                "mean_aim_dv": round(adv, 4),
                "aim_samples": g["aim_w"],
                "low_rate_1hz": g["low_rate_1hz"],
                "headline": headline,
            }
        )

    # Sort Placeable first only when viewing ALL categories? Always rank by Wilson LB + Placeable preference
    cards.sort(key=lambda c: (c["priority"] if cat_key == "ALL" else 0, -c["wilson_lb_pct"], -c["rounds_with_cast"], c["callout"]))
    top_cards = cards[: max(1, top_n)]
    kde_grid = compute_kde_grid(kde_points, grid_size=grid_size, bandwidth=bandwidth) if map_key != "ALL" else []
    quality_pct = round(100.0 * ok_quality_casts / total_casts, 1) if total_casts > 0 else None

    return {
        "filters": {
            "team": team,
            "map": map_key,
            "side": side_key,
            "phase": phase,
            "category": cat_key,
            "agent": ag_key,
            "player": player,
            "ability": ab_key,
            "division": division,
            "patch": patch,
            "comp": comp,
            "eco_tier": eco_key,
        },
        "total_casts": total_casts,
        "total_clusters": len(cards),
        "quality_ok_pct": quality_pct,
        "callout_distribution": callout_dist,
        "phase_totals": phase_totals,
        "category_counts": cat_counts,
        "kde_grid": kde_grid,
        "clusters": top_cards,
        "note": "Cast position + interpolated aim ray & +/-18 deg uncertainty cone from GRID supplement (exact landing spot is NOT recorded by GRID).",
    }
