"""Anti-Strat generator, Cloud9 / Cloud9 GC self-scouting auditor & SHA-256 briefing ledger."""

from __future__ import annotations

import hashlib
import json
from typing import Any

# Deterministic counter-utility matrix tied to recurring opponent habits
COUNTERPLAY_RECIPES: dict[str, dict[str, str]] = {
    "trapwire": {
        "counter_agents": "Sova / Fade / Raze / KAY/O",
        "action": "Pre-clear choke entry with Sova Shock Bolt or Raze Paint Shells before barrier timing; alternatively suppress Cypher with ZERO/POINT to drop global wires.",
    },
    "spycam": {
        "counter_agents": "Omen / Sova / Yoru",
        "action": "Smoke high default cam ledges on entry or break with silent pistol pre-aim before committing primary Duelist.",
    },
    "cyber-cage": {
        "counter_agents": "Sova / Fade / Breach",
        "action": "Wait 7.25s cage duration or force spam through cage edges using Recon Bolt / Haunt reveal before crossing.",
    },
    "turret": {
        "counter_agents": "Omen / Jett / Raze / Breach",
        "action": "Smoke off turret line-of-sight or shoulder-bait shots with utility, then force Killjoy off-anchor so turret deactivates outside range.",
    },
    "alarmbot": {
        "counter_agents": "Raze / Sova / KAY/O",
        "action": "Throw Paint Shells or Shock Bolt into default lane choke before contact to clear Alarmbot + Nanoswarm combo together.",
    },
    "nanoswarm": {
        "counter_agents": "Raze / Sova / Kay/O",
        "action": "Bait early Nanoswarm pops with a fake sound cue or recon drone; execute during the 3-second clear window before post-plant mollies stack.",
    },
    "shear": {
        "counter_agents": "Yoru / Omen / Jett / Breach",
        "action": "Send a fake entry clone/flash to trigger Vyse wall early, splitting the anchor while rotating through Mid.",
    },
    "arc-rose": {
        "counter_agents": "Fade / Sova / Omen",
        "action": "Reveal wall-placed flash angles with Recon/Haunt and double-swing after Arc Rose pops, or break the visible eye on peek.",
    },
    "razorvine": {
        "counter_agents": "Jett / Raze / Omen",
        "action": "Bypass trapped chokepoint via vertical dash/blast-pack or delayed split once Razorvine expires.",
    },
    "trademark": {
        "counter_agents": "Sova / Fade / Yoru",
        "action": "Use Prowler/Clone to trip Trademark safely or punish Chamber flank trips with a late lurk clear.",
    },
    "barrier-mesh": {
        "counter_agents": "Raze / Sova / Odin",
        "action": "Focus fire the center disc immediately (break time ~1.5s concentrated rifle fire) or route through secondary lane.",
    },
    "sonic-sensor": {
        "counter_agents": "Omen / Sova / Fade",
        "action": "Silent-walk past default Sonic Sensor placement or pop with recon/molly utility before loud execute.",
    },
}


def build_anti_strat_plan(
    utility_result: dict[str, Any],
    operator_result: dict[str, Any],
    *,
    mode: str = "opponent",
    target_team: str = "ALL",
) -> dict[str, Any]:
    """Generate data-backed anti-strat prescriptions or self-scouting leak warnings."""
    is_self = mode.startswith("self")
    clusters = utility_result.get("clusters") or []
    recommendations: list[dict[str, Any]] = []

    for cl in clusters[:6]:
        ab = str(cl.get("ability") or "")
        recipe = COUNTERPLAY_RECIPES.get(ab)
        if recipe is None:
            if cl.get("category") == "SMOKE":
                recipe = {
                    "counter_agents": "Sova / Fade / Yoru",
                    "action": "Punish predictable recurring smoke timing by contesting neutral space early or flashing straight through the smoke edge with coordinated swing.",
                }
            elif cl.get("category") == "RECON":
                recipe = {
                    "counter_agents": "Omen / Astra / KAY/O",
                    "action": "Hold deep anti-recon off-angles for the first 12s, break dart immediately, or fast-hit opposite site while info utility is on cooldown.",
                }
            else:
                recipe = {
                    "counter_agents": "KAY/O / Breach / Sova",
                    "action": "Trade early utility with counter-info or suppress timing window when opponent repeats this cast zone.",
                }

        risk_level = (
            "HIGH"
            if cl["wilson_lb_pct"] >= 50.0 and cl["rounds_with_cast"] >= 4
            else ("MEDIUM" if cl["wilson_lb_pct"] >= 30.0 else "WATCH")
        )
        recommendations.append(
            {
                "kind": "self_leak" if is_self else "anti_strat",
                "risk": risk_level,
                "map": cl["map"],
                "side": cl["side"],
                "callout": cl["callout"],
                "ability": cl["ability_name"],
                "phase": cl["phase"],
                "evidence": f"{cl['rounds_with_cast']}/{cl['total_rounds']} rounds ({cl['rate_pct']}%, Wilson LB {cl['wilson_lb_pct']}%)",
                "counter_agents": recipe["counter_agents"],
                "prescription": (
                    f"Predictable {target_team} habit detected — vary timing/zone on {cl['callout']} ({cl['phase']}) so opponents cannot pre-clear with {recipe['counter_agents']}."
                    if is_self
                    else recipe["action"]
                ),
            }
        )

    # Add Operator / Glass Cannon anti-strat card when evidence exists
    op_rounds = int(operator_result.get("weapon_rounds", 0))
    gc_pct = operator_result.get("glass_cannon_pct")
    early_pct = operator_result.get("aggressive_0_20s_pct")
    if op_rounds >= 3:
        if gc_pct is not None and gc_pct >= 30.0:
            op_action = (
                f"Target Glass Cannon Operator ({gc_pct}% light/no armor) with Odin wall-bang spam, "
                "chip mollies, and dual-flash peeks — 125 HP collapses under collateral spam."
            )
            op_agents = "Sova / Fade / Breach / Odin"
            risk = "HIGH"
        elif early_pct is not None and early_pct >= 50.0:
            op_action = (
                f"Respect aggressive 0–20s Op timing ({early_pct}% early duels). Smoke primary lane at barrier drop "
                "and re-contest after 22s when the sniper rotates to passive anchor angles."
            )
            op_agents = "Omen / Viper / KAY/O"
            risk = "HIGH"
        else:
            op_action = (
                "Isolate the Operator with jump-peeks and flash-swing trades on retake. Avoid dry solo peeks into "
                "anchored passive lines after 20s."
            )
            op_agents = "Jett / Yoru / Omen"
            risk = "MEDIUM"
        recommendations.append(
            {
                "kind": "operator_leak" if is_self else "operator_counter",
                "risk": risk,
                "map": utility_result.get("filters", {}).get("map", "ALL"),
                "side": utility_result.get("filters", {}).get("side", "ALL"),
                "callout": "Operator / Odin Economy",
                "ability": operator_result.get("weapon", "operator").title(),
                "phase": "0-20s" if (early_pct or 0.0) >= 50.0 else "20-40s",
                "evidence": f"{op_rounds}/{operator_result.get('total_rounds', 0)} rounds ({operator_result.get('buy_rate_pct')}% buy)",
                "counter_agents": op_agents,
                "prescription": (
                    f"Self-scout alert: {target_team} exposes predictable Op economy/timing. Mix rifles/outlaw fake rounds to break enemy smoke pre-allocation."
                    if is_self
                    else op_action
                ),
            }
        )

    timeout_checklist: list[str] = []
    for idx, rec in enumerate(recommendations[:3], start=1):
        prefix = "BREAK HABIT" if is_self else "COUNTER"
        timeout_checklist.append(
            f"{idx}. [{prefix}] {rec['ability']} @ {rec['callout']} ({rec['phase']}) — {rec['counter_agents']}"
        )
    if not timeout_checklist:
        timeout_checklist.append("1. No high-confidence patterns triggered under active filters — broaden Map/Patch scope.")

    payload_digest = hashlib.sha256(
        json.dumps(
            {"mode": mode, "team": target_team, "recs": recommendations},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    return {
        "mode": mode,
        "target_team": target_team,
        "count": len(recommendations),
        "timeout_checklist": timeout_checklist,
        "recommendations": recommendations,
        "sha256": payload_digest,
    }


def render_markdown_briefing(
    *,
    utility_result: dict[str, Any],
    operator_result: dict[str, Any],
    anti_strat: dict[str, Any],
) -> str:
    """Export a clean 1-page Coach Tactical Briefing in Markdown with SHA-256 provenance."""
    flt = utility_result.get("filters") or {}
    lines = [
        f"# StrataVal Tactical Briefing — {anti_strat.get('target_team', 'ALL')}",
        "",
        f"- **Mode:** `{anti_strat.get('mode', 'opponent')}`",
        f"- **Scope:** Map `{str(flt.get('map', 'ALL')).upper()}` | Side `{flt.get('side', 'ALL')}` | Phase `{flt.get('phase', 'ALL')}` | Patch `{flt.get('patch', 'ALL')}` | Comp `{flt.get('comp', 'ALL')}` | Eco `{flt.get('eco_tier', 'ALL')}`",
        f"- **Supplement Integrity:** `{utility_result.get('quality_ok_pct', 'N/A')}%` `quality=ok` casts (`{utility_result.get('total_casts', 0)}` total casts across `{utility_result.get('total_clusters', 0)}` hotspots)",
        f"- **Evidence Hash (SHA-256):** `{anti_strat.get('sha256', '')[:24]}...`",
        "",
        "## 0. 3-Bullet Timeout Checklist (15-Second Stage Call)",
        *[f"- {item}" for item in (anti_strat.get("timeout_checklist") or [])],
        "",
        "## 1. Key Evidence-Backed Utility Tendencies",
    ]
    clusters = utility_result.get("clusters") or []
    if not clusters:
        lines.append("- No utility hotspots recorded under the active filters.")
    else:
        for cl in clusters[:8]:
            lines.append(
                f"- **[{cl['category']}] {cl['callout']} ({cl['phase']}, {cl['side'].title()}):** {cl['headline']}"
            )
    lines.extend(
        [
            "",
            "## 2. Operator & Odin Tendency Summary",
            f"- {operator_result.get('headline', 'N/A')}",
            f"- Glass Cannon (`<= 5,100 cr / light armor`): `{operator_result.get('glass_cannon_pct', 'N/A')}%` | First Blood Win Rate: `{operator_result.get('first_blood_win_pct', 'N/A')}%`",
            "",
            "## 3. Anti-Strat / Self-Scout Action Items",
        ]
    )
    recs = anti_strat.get("recommendations") or []
    if not recs:
        lines.append("- No high-confidence prescriptions triggered under the active filters.")
    else:
        for r in recs:
            lines.append(
                f"- **[{r['risk']}] {r['ability']} @ {r['callout']} ({r['evidence']}):** {r['prescription']} *(Suggested: {r['counter_agents']})*"
            )
    lines.extend(
        [
            "",
            "---",
            "*Note: Spatial projections show cast position + interpolated aim ray direction from GRID ability supplements. Exact landing spot is not recorded in GRID feeds.*",
        ]
    )
    return "\n".join(lines) + "\n"
