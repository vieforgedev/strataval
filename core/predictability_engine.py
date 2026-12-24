"""Shannon Entropy Predictability Index, Jensen-Shannon Divergence & Spike Plant / Retake Engine."""

from __future__ import annotations

import math
from typing import Any

from .utility_engine import wilson_interval


def shannon_predictability_index(counts: dict[str, int]) -> dict[str, Any]:
    """Compute normalized Shannon Predictability Index in [0.0, 100.0].

    100.0 = completely deterministic / telegraphed (all events hit one callout).
      0.0 = maximally uniform / unpredictable across all observed callouts.
    """
    positives = {k: int(v) for k, v in counts.items() if int(v) > 0}
    total = sum(positives.values())
    n_bins = len(positives)
    if total <= 0:
        return {"score": None, "entropy_bits": None, "max_bits": None, "bins": 0, "tier": "NO_DATA"}
    if n_bins == 1:
        # Single-zone focus: deterministic if supported by >= 3 samples, watch otherwise
        score = 100.0 if total >= 3 else round(40.0 + 20.0 * total, 1)
        return {
            "score": score,
            "entropy_bits": 0.0,
            "max_bits": 0.0,
            "bins": 1,
            "tier": "CRITICAL" if score >= 80.0 else "MODERATE",
        }

    entropy = 0.0
    for v in positives.values():
        p = v / total
        entropy -= p * math.log2(p)
    max_h = math.log2(n_bins)
    norm_h = min(1.0, max(0.0, entropy / max_h)) if max_h > 0.0 else 0.0
    pred_score = round((1.0 - norm_h) * 100.0, 1)
    tier = "CRITICAL" if pred_score >= 65.0 else ("MODERATE" if pred_score >= 35.0 else "BALANCED")
    return {
        "score": pred_score,
        "entropy_bits": round(entropy, 3),
        "max_bits": round(max_h, 3),
        "bins": n_bins,
        "tier": tier,
    }


def jensen_shannon_divergence(dist_p: dict[str, float], dist_q: dict[str, float]) -> float:
    """Compute symmetric, bounded base-2 Jensen-Shannon Divergence strictly in [0.0, 1.0]."""
    clean_p = {k: max(0.0, float(v)) for k, v in dist_p.items() if float(v) > 0.0}
    clean_q = {k: max(0.0, float(v)) for k, v in dist_q.items() if float(v) > 0.0}
    sum_p = sum(clean_p.values())
    sum_q = sum(clean_q.values())
    if sum_p <= 0.0 or sum_q <= 0.0:
        return 0.0

    keys = sorted(set(clean_p) | set(clean_q))
    kl_pm = 0.0
    kl_qm = 0.0
    for k in keys:
        p = clean_p.get(k, 0.0) / sum_p
        q = clean_q.get(k, 0.0) / sum_q
        m = 0.5 * (p + q)
        if p > 0.0 and m > 0.0:
            kl_pm += p * math.log2(p / m)
        if q > 0.0 and m > 0.0:
            kl_qm += q * math.log2(q / m)
    jsd = 0.5 * (kl_pm + kl_qm)
    return round(min(1.0, max(0.0, jsd)), 4)


def compare_teams_jsd(
    utility_records: list[dict[str, Any]],
    *,
    team_a: str,
    team_b: str,
    map_name: str = "ALL",
    side: str = "ALL",
    category: str = "ALL",
) -> dict[str, Any]:
    """Compare Team A vs Team B spatial callout & round-clock distributions via JSD."""
    mp_key = map_name.lower().strip() if map_name != "ALL" else "ALL"
    sd_key = side.lower().strip() if side != "ALL" else "ALL"
    cat_key = category.upper().strip()

    def _collect(target: str) -> tuple[dict[str, int], dict[str, int], int]:
        co_map: dict[str, int] = {}
        ph_map: dict[str, int] = {"0-20s": 0, "20-40s": 0, "40s+": 0}
        tot = 0
        for r in utility_records:
            if target != "ALL" and r.get("team") != target:
                continue
            if mp_key != "ALL" and r.get("map", "").lower() != mp_key:
                continue
            if sd_key != "ALL" and r.get("side", "").lower() != sd_key:
                continue
            if cat_key != "ALL" and str(r.get("category") or "").upper() != cat_key:
                continue
            c = int(r.get("casts", 0))
            if c <= 0:
                continue
            co = str(r.get("callout") or "Map Zone")
            co_map[co] = co_map.get(co, 0) + c
            ph = str(r.get("phase") or "0-20s")
            ph_map[ph] = ph_map.get(ph, 0) + c
            tot += c
        return co_map, ph_map, tot

    co_a, ph_a, tot_a = _collect(team_a)
    co_b, ph_b, tot_b = _collect(team_b)
    callout_jsd = jensen_shannon_divergence({k: float(v) for k, v in co_a.items()}, {k: float(v) for k, v in co_b.items()})
    phase_jsd = jensen_shannon_divergence({k: float(v) for k, v in ph_a.items()}, {k: float(v) for k, v in ph_b.items()})
    pred_a = shannon_predictability_index(co_a)
    pred_b = shannon_predictability_index(co_b)

    # Top divergent callouts (biggest share delta between Team A and Team B)
    all_cos = sorted(set(co_a) | set(co_b))
    deltas: list[dict[str, Any]] = []
    for co in all_cos:
        sa = (100.0 * co_a.get(co, 0) / tot_a) if tot_a > 0 else 0.0
        sb = (100.0 * co_b.get(co, 0) / tot_b) if tot_b > 0 else 0.0
        deltas.append(
            {
                "callout": co,
                "team_a_pct": round(sa, 1),
                "team_b_pct": round(sb, 1),
                "delta_pct": round(sa - sb, 1),
            }
        )
    deltas.sort(key=lambda d: (-abs(d["delta_pct"]), d["callout"]))

    if tot_a == 0 or tot_b == 0:
        summary = f"Insufficient samples to compare {team_a} vs {team_b} under the active map/side filters."
    elif callout_jsd >= 0.45:
        summary = f"High tactical divergence (JSD {callout_jsd:.2f}): {team_a} and {team_b} contest very different zones — biggest gap at {deltas[0]['callout']} ({deltas[0]['delta_pct']:+.1f}%)."
    elif callout_jsd >= 0.20:
        summary = f"Moderate spatial divergence (JSD {callout_jsd:.2f}): {team_a} vs {team_b} diverge most at {deltas[0]['callout']} ({deltas[0]['delta_pct']:+.1f}%)."
    else:
        summary = f"Mirror-style spatial profile (JSD {callout_jsd:.2f}): {team_a} and {team_b} favor nearly identical utility zones."

    return {
        "team_a": team_a,
        "team_b": team_b,
        "casts_a": tot_a,
        "casts_b": tot_b,
        "callout_jsd": callout_jsd,
        "phase_jsd": phase_jsd,
        "predictability_a": pred_a,
        "predictability_b": pred_b,
        "top_divergences": deltas[:6],
        "summary": summary,
    }


def summarize_spike_plants(
    plant_records: list[dict[str, Any]],
    *,
    team: str = "ALL",
    map_name: str = "ALL",
    side: str = "ALL",
    patch: str = "ALL",
    division: str = "ALL",
) -> dict[str, Any]:
    """Aggregate Spike Plant Site Clustering, Post-Plant Win% & Defender Retake Win%."""
    mp_key = map_name.lower().strip() if map_name != "ALL" else "ALL"
    sd_key = side.lower().strip() if side != "ALL" else "ALL"

    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    atk_plants = 0
    atk_wins = 0
    def_retakes = 0
    def_wins = 0

    for rec in plant_records:
        if team != "ALL" and rec.get("team") != team:
            continue
        if mp_key != "ALL" and rec.get("map", "").lower() != mp_key:
            continue
        if sd_key != "ALL" and rec.get("side", "").lower() != sd_key:
            continue
        if patch != "ALL" and rec.get("patch") != patch:
            continue
        if division != "ALL" and rec.get("division") != division:
            continue
        cnt = int(rec.get("plants", 0))
        wins = int(rec.get("wins", 0))
        if cnt <= 0:
            continue
        rs = str(rec.get("side") or "").lower()
        if rs == "attacker":
            atk_plants += cnt
            atk_wins += wins
        elif rs == "defender":
            def_retakes += cnt
            def_wins += wins

        co = str(rec.get("callout") or "Site")
        g = grouped.setdefault((co, rs), {"callout": co, "side": rs, "plants": 0, "wins": 0, "su": 0.0, "sv": 0.0})
        g["plants"] += cnt
        g["wins"] += wins
        g["su"] += float(rec.get("u", 0.5)) * cnt
        g["sv"] += float(rec.get("v", 0.5)) * cnt

    spots: list[dict[str, Any]] = []
    co_totals: dict[str, int] = {}
    for g in grouped.values():
        p_cnt = g["plants"]
        w_cnt = g["wins"]
        win_p, win_lo, _ = wilson_interval(w_cnt, p_cnt)
        co_totals[g["callout"]] = co_totals.get(g["callout"], 0) + p_cnt
        spots.append(
            {
                "callout": g["callout"],
                "side": g["side"],
                "plants": p_cnt,
                "wins": w_cnt,
                "win_pct": round(win_p * 100.0, 1),
                "wilson_lb_pct": round(win_lo * 100.0, 1),
                "u": round(g["su"] / p_cnt, 4),
                "v": round(g["sv"] / p_cnt, 4),
            }
        )
    spots.sort(key=lambda s: (-s["plants"], -s["win_pct"], s["callout"]))
    pred = shannon_predictability_index(co_totals)

    return {
        "attacker_plants": atk_plants,
        "postplant_win_pct": round(100.0 * atk_wins / atk_plants, 1) if atk_plants > 0 else None,
        "defender_retake_attempts": def_retakes,
        "defender_retake_win_pct": round(100.0 * def_wins / def_retakes, 1) if def_retakes > 0 else None,
        "plant_concentration": pred,
        "hotspots": spots[:14],
    }
