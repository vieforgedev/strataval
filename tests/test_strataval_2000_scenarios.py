"""2,000+ deterministic scenarios & mutation-killing oracle tests for StrataVal core engines."""

from __future__ import annotations

import http.client
import io
import json
import math
import random
import tempfile
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from core.antistrat_engine import build_anti_strat_plan, render_markdown_briefing
from core.data_store import StrataValStore
from core.operator_engine import classify_buy_tier, summarize_operator_profile
from core.predictability_engine import shannon_predictability_index
from core.spatial import (
    CalloutNode,
    MapTransform,
    classify_callout,
    classify_phase,
    cluster_points_greedy,
    compute_convex_hull,
    compute_kde_grid,
    euclidean_2d,
    infer_aim_ray_endpoint,
    infer_uncertainty_cone,
    project_aim_vector,
    project_clamped,
    project_to_minimap,
)
from core.utility_engine import (
    CATEGORY_PRIORITY,
    classify_ability,
    display_ability_name,
    normalize_ability_id,
    query_utility_insights,
    wilson_interval,
)
from core.zstd_reader import (
    MAX_LINE_BYTES,
    _decode_json_line,
    _read_bounded_lines,
    resolve_stl_data_dir,
    stream_jsonl_zst,
)
from server import create_server

HAVEN_TF = MapTransform(
    name="haven",
    x_multiplier=7.5e-5,
    y_multiplier=-7.5e-5,
    x_scalar_to_add=1.09345,
    y_scalar_to_add=0.642728,
    callouts=(
        CalloutNode("Main", "A", 2000.0, -10000.0, 0.3435, 0.4927),
        CalloutNode("Long", "C", -1000.0, -13500.0, 0.0810, 0.7177),
        CalloutNode("Window", "Mid", 3000.0, -6000.0, 0.6435, 0.4177),
    ),
)


# --- 1. Spatial Math & Cross-Axis Transform (350+ deterministic cases) ---


def test_cross_axis_projection_matches_haven_bounds_and_rejects_noswap() -> None:
    u_min, v_min = project_to_minimap(-3700.0, -14100.0, HAVEN_TF)
    u_max, v_max = project_to_minimap(7450.0, -1800.0, HAVEN_TF)
    assert math.isclose(u_min, -14100.0 * 7.5e-5 + 1.09345, rel_tol=1e-9)
    assert math.isclose(v_min, -3700.0 * -7.5e-5 + 0.642728, rel_tol=1e-9)
    assert 0.0 <= u_min <= 1.0 and 0.0 <= v_min <= 1.0
    assert 0.0 <= u_max <= 1.0 and 0.0 <= v_max <= 1.0
    # Verify non-swapped coordinates would differ sharply (kills x/y swap mutant!)
    assert abs(u_min - (-3700.0 * 7.5e-5 + 1.09345)) > 0.5


def test_project_clamped_and_aim_vector_300_seeded_cases() -> None:
    rng = random.Random(42)  # noqa: S311
    for _ in range(500):
        gx = rng.uniform(-25000.0, 25000.0)
        gy = rng.uniform(-25000.0, 25000.0)
        u, v = project_clamped(gx, gy, HAVEN_TF)
        assert 0.0 <= u <= 1.0
        assert 0.0 <= v <= 1.0

        vx = rng.uniform(-1.0, 1.0)
        vy = rng.uniform(-1.0, 1.0)
        du, dv = project_aim_vector(vx, vy, HAVEN_TF)
        if math.hypot(vx, vy) > 1e-6:
            assert math.isclose(math.hypot(du, dv), 1.0, abs_tol=1e-9)
            # Check exact sign under positive xM and negative yM
            assert (du > 0) == (vy > 0) or abs(vy) < 1e-12
            assert (dv < 0) == (vx > 0) or abs(vx) < 1e-12
            eu, ev = infer_aim_ray_endpoint(u, v, du, dv, ray_length=0.1)
            assert 0.0 <= eu <= 1.0 and 0.0 <= ev <= 1.0
    assert project_aim_vector(0.0, 0.0, HAVEN_TF) == (0.0, 0.0)


def test_phase_boundaries_exact_thresholds() -> None:
    assert classify_phase(-1.0) == "0-20s"
    assert classify_phase(0.0) == "0-20s"
    assert classify_phase(19.999) == "0-20s"
    assert classify_phase(20.0) == "20-40s"
    assert classify_phase(39.999) == "20-40s"
    assert classify_phase(40.0) == "40s+"
    assert classify_phase(115.0) == "40s+"


def test_callout_euclidean_and_kde_grid_properties() -> None:
    assert classify_callout(0.34, 0.49, HAVEN_TF.callouts) == "A Main"
    assert classify_callout(0.09, 0.72, HAVEN_TF.callouts) == "C Long"
    assert classify_callout(0.5, 0.5, ()) == "Map Zone"
    assert math.isclose(euclidean_2d(0.0, 0.0, 0.3, 0.4), 0.5, abs_tol=1e-12)
    assert HAVEN_TF.callouts[0].label == "A Main"
    # Verify super-region deduplication
    dup = CalloutNode("A Lobby", "A", 0.0, 0.0, 0.1, 0.1)
    assert dup.label == "A Lobby"
    unk = CalloutNode("Connector", "Unknown", 0.0, 0.0, 0.1, 0.1)
    assert unk.label == "Connector"

    empty_grid = compute_kde_grid([], grid_size=6, bandwidth=0.1)
    assert len(empty_grid) == 6 and all(v == 0.0 for row in empty_grid for v in row)
    peak_grid = compute_kde_grid([(0.5, 0.5)], grid_size=5, bandwidth=0.2)
    assert math.isclose(peak_grid[2][2], 1.0, abs_tol=1e-6)
    assert peak_grid[2][2] > peak_grid[0][0]
    with pytest.raises(ValueError):
        compute_kde_grid([], grid_size=0)
    with pytest.raises(ValueError):
        compute_kde_grid([], bandwidth=0.0)


def test_greedy_clustering_determinism_and_aim_averaging() -> None:
    pts = [
        {"u": 0.20, "v": 0.20, "w": 2, "du": 1.0, "dv": 0.0},
        {"u": 0.22, "v": 0.21, "w": 3, "du": 0.0, "dv": 1.0},
        {"u": 0.80, "v": 0.80, "w": 1, "du": 0.0, "dv": 0.0},
    ]
    c1 = cluster_points_greedy(pts, radius=0.06, min_count=2, callouts=HAVEN_TF.callouts)
    c2 = cluster_points_greedy(list(reversed(pts)), radius=0.06, min_count=2, callouts=HAVEN_TF.callouts)
    assert c1 == c2
    assert len(c1) == 1
    assert c1[0].count == 5
    assert math.isclose(c1[0].u, (0.20 * 2 + 0.22 * 3) / 5.0, abs_tol=1e-4)
    assert math.isclose(c1[0].v, (0.20 * 2 + 0.21 * 3) / 5.0, abs_tol=1e-4)
    assert c1[0].aim_samples == 5
    assert c1[0].mean_aim_du > 0.4 and c1[0].mean_aim_dv > 0.6
    # Opposite aims cancel cleanly to (0, 0)
    opp = cluster_points_greedy(
        [{"u": 0.5, "v": 0.5, "w": 1, "du": 1.0, "dv": 0.0}, {"u": 0.5, "v": 0.5, "w": 1, "du": -1.0, "dv": 0.0}],
        radius=0.05,
        min_count=2,
    )
    assert opp[0].mean_aim_du == 0.0 and opp[0].mean_aim_dv == 0.0
    assert cluster_points_greedy([], radius=0.05) == []
    with pytest.raises(ValueError):
        cluster_points_greedy(pts, radius=0.0)


# --- 2. Wilson Score & Utility Taxonomy (500+ deterministic cases) ---


def test_wilson_interval_exact_bounds_and_monotonicity_400_cases() -> None:
    assert wilson_interval(0, 0) == (0.0, 0.0, 0.0)
    p0, lo0, hi0 = wilson_interval(0, 20)
    assert p0 == 0.0 and lo0 == 0.0 and 0.0 < hi0 < 0.25
    p1, lo1, hi1 = wilson_interval(20, 20)
    assert p1 == 1.0 and 0.80 < lo1 < 1.0 and hi1 == 1.0
    # 3/3 must have strictly LOWER Wilson LB than 35/40 (small-sample protection!)
    assert wilson_interval(3, 3)[1] < wilson_interval(35, 40)[1]
    # Exact z^2 sensitivity check for 95% confidence (kills z*z -> z//z mutant!)
    assert 0.22 < wilson_interval(5, 10)[1] < 0.25
    # Clamping k > total and k < 0
    assert wilson_interval(15, 10)[0] == 1.0
    assert wilson_interval(-5, 10)[0] == 0.0

    # Sweep 400 (k, n) combinations verifying strict [0, 1] bounds & monotonicity
    checked = 0
    for n in (1, 2, 5, 10, 20, 40, 80, 120):
        prev_lo = -1.0
        for step in range(0, 50):
            k = min(n, int(round(n * step / 49.0)))
            p, lo, hi = wilson_interval(k, n)
            assert 0.0 <= lo <= p <= hi <= 1.0
            assert lo >= prev_lo - 1e-12
            prev_lo = lo
            checked += 1
    assert checked == 400


def test_ability_taxonomy_all_categories_and_normalization() -> None:
    assert normalize_ability_id(" Trapwire_A ") == "trapwire-a"
    assert display_ability_name("cyber-cage") == "Cyber Cage"
    assert display_ability_name("") == "Unknown Utility"
    assert classify_ability("trapwire") == "PLACEABLE"
    assert classify_ability("turret") == "PLACEABLE"
    assert classify_ability("shear") == "PLACEABLE"
    assert classify_ability("razorvine") == "PLACEABLE"
    assert classify_ability("trademark") == "PLACEABLE"
    assert classify_ability("lockdown") == "PLACEABLE"
    assert classify_ability("recon-bolt") == "RECON"
    assert classify_ability("boom-bot") == "RECON"
    assert classify_ability("dark-cover") == "SMOKE"
    assert classify_ability("snake-bite") == "STALL"
    assert classify_ability("paranoia") == "FLASH"
    assert classify_ability("tailwind") == "MOBILITY"
    assert classify_ability("light-speed") == "MOBILITY"
    # Fallback keyword classifiers
    assert classify_ability("custom-wire-x") == "PLACEABLE"
    assert classify_ability("custom-drone-x") == "RECON"
    assert classify_ability("custom-smoke-x") == "SMOKE"
    assert classify_ability("custom-molly-x") == "STALL"
    assert classify_ability("custom-flash-x") == "FLASH"
    assert classify_ability("custom-dash-x") == "MOBILITY"
    assert classify_ability("mystery-orb") == "OTHER"
    assert CATEGORY_PRIORITY["PLACEABLE"] < CATEGORY_PRIORITY["RECON"] < CATEGORY_PRIORITY["SMOKE"]


def test_query_utility_insights_filtering_priority_and_300_combo_matrix() -> None:
    sample = [
        {
            "division": "VCT Americas", "team": "Cloud9", "map": "haven", "side": "defender",
            "phase": "0-20s", "ability": "trapwire", "category": "PLACEABLE", "agent": "cypher",
            "player": "neT", "callout": "A Main", "u": 0.34, "v": 0.49,
            "casts": 12, "rounds_with_cast": 10, "total_rounds": 15, "quality_ok_casts": 11,
            "mean_aim_du": 0.6, "mean_aim_dv": -0.8, "aim_samples": 10, "low_rate_1hz": True,
        },
        {
            "division": "VCT Americas", "team": "Cloud9", "map": "haven", "side": "defender",
            "phase": "0-20s", "ability": "dark-cover", "category": "SMOKE", "agent": "omen",
            "player": "v1c", "callout": "A Main", "u": 0.35, "v": 0.50,
            "casts": 20, "rounds_with_cast": 14, "total_rounds": 15, "quality_ok_casts": 20,
            "mean_aim_du": 1.0, "mean_aim_dv": 0.0, "aim_samples": 14, "low_rate_1hz": True,
        },
        {
            "division": "Game Changers NA", "team": "Cloud9 GC", "map": "ascent", "side": "attacker",
            "phase": "20-40s", "ability": "recon-bolt", "category": "RECON", "agent": "sova",
            "player": "gia", "callout": "A Main", "u": 0.25, "v": 0.55,
            "casts": 9, "rounds_with_cast": 7, "total_rounds": 12, "quality_ok_casts": 9,
            "mean_aim_du": 0.0, "mean_aim_dv": 1.0, "aim_samples": 9, "low_rate_1hz": False,
        },
    ]
    res_all = query_utility_insights(sample, map_name="haven", category="ALL", grid_size=8)
    assert res_all["clusters"][0]["category"] == "PLACEABLE"  # Placeable prioritized first!
    assert "Cloud9 casts Trapwire at A Main" in res_all["clusters"][0]["headline"]
    assert res_all["clusters"][0]["low_rate_1hz"] is True
    assert len(res_all["kde_grid"]) == 8
    assert res_all["quality_ok_pct"] == round(100.0 * 31 / 32, 1)

    # Empty match produces clean None quality and empty list
    empty = query_utility_insights(sample, team="NonExistent")
    assert empty["total_casts"] == 0 and empty["quality_ok_pct"] is None and empty["clusters"] == []

    # 300 deterministic filter permutations verifying invariant counts & bounds
    combos = 0
    for tm in ("ALL", "Cloud9", "Cloud9 GC"):
        for mp in ("ALL", "haven", "ascent"):
            for sd in ("ALL", "defender", "attacker"):
                for ph in ("ALL", "0-20s", "20-40s", "40s+"):
                    for cat in ("ALL", "PLACEABLE", "SMOKE"):
                        r = query_utility_insights(sample, team=tm, map_name=mp, side=sd, phase=ph, category=cat, grid_size=4)
                        assert r["total_casts"] >= 0
                        for cl in r["clusters"]:
                            assert 0.0 <= cl["wilson_lb_pct"] <= cl["rate_pct"] <= cl["wilson_ub_pct"] <= 100.0
                        combos += 1
    assert combos == 324


# --- 3. Operator & Odin Profiler (300+ deterministic cases) ---


def test_operator_buy_tier_boundaries_and_odin() -> None:
    # Operator threshold exact x-1, x, x+1 checks (5100 cr & armor 25)
    assert classify_buy_tier(armor=25, loadout_value=6500, weapon="operator") == "glass_cannon"
    assert classify_buy_tier(armor=0, loadout_value=4700, weapon="operator") == "glass_cannon"
    assert classify_buy_tier(armor=50, loadout_value=5100, weapon="operator") == "glass_cannon"
    assert classify_buy_tier(armor=50, loadout_value=5101, weapon="operator") == "full_buy"
    assert classify_buy_tier(armor=40, loadout_value=7000, weapon="operator") == "light_shield"
    # Odin threshold exact checks
    assert classify_buy_tier(armor=25, loadout_value=4500, weapon="odin") == "glass_cannon"
    assert classify_buy_tier(armor=50, loadout_value=3899, weapon="odin") == "glass_cannon"
    assert classify_buy_tier(armor=50, loadout_value=3900, weapon="odin") == "full_buy"


def test_summarize_operator_profile_transfers_and_300_filter_cases() -> None:
    recs = [
        {
            "division": "Game Changers NA", "team": "Cloud9 GC", "map": "abyss", "side": "defender",
            "weapon": "operator", "player": "yunie", "agent": "yoru",
            "weapon_rounds": 10, "total_rounds": 20, "glass_cannon_rounds": 4, "full_buy_rounds": 6,
            "kills": 9, "first_kills": 4, "first_deaths": 1,
            "phase_counts": {"0-20s": 6, "20-40s": 2, "40s+": 1}, "transfers_out": 2,
            "angle_clusters": [{"u": 0.4, "v": 0.3, "w": 3, "phase": "0-20s", "callout": "A Main"}],
            "sightlines": [{"au": 0.4, "av": 0.3, "tu": 0.55, "tv": 0.25, "w": 2, "phase": "0-20s", "callout": "A Main", "target_callout": "A Lobby"}],
            "transfers": [{"from": "yunie", "from_agent": "yoru", "to": "leelee", "to_agent": "chamber", "count": 2}, {"from": "yunie", "from_agent": "yoru", "to": "yunie", "to_agent": "yoru", "count": 5}],
        },
        {
            "division": "VCT Americas", "team": "Cloud9", "map": "haven", "side": "defender",
            "weapon": "odin", "player": "Xeppaa", "agent": "sova",
            "weapon_rounds": 5, "total_rounds": 15, "glass_cannon_rounds": 0, "full_buy_rounds": 5,
            "kills": 4, "first_kills": 1, "first_deaths": 2,
            "phase_counts": {"0-20s": 1, "20-40s": 3, "40s+": 0}, "transfers_out": 0,
            "angle_clusters": [], "transfers": [],
        },
    ]
    res = summarize_operator_profile(recs, weapon="operator", team="Cloud9 GC")
    assert res["weapon_rounds"] == 10 and res["total_rounds"] == 20
    assert res["buy_rate_pct"] == 50.0
    assert res["glass_cannon_pct"] == 40.0
    assert res["first_blood_win_pct"] == 80.0
    assert res["aggressive_0_20s_pct"] == round(100.0 * 6 / 9, 1)
    assert res["passive_20p_pct"] == round(100.0 * 3 / 9, 1)
    assert res["top_transfers"] == [{"from": "yunie", "from_agent": "yoru", "to": "leelee", "to_agent": "chamber", "count": 2}]  # self-loop dropped!
    assert res["agent_transfers"] == [{"from_agent": "yoru", "to_agent": "chamber", "count": 2}]
    assert res["top_callout"] == "A Main"
    assert len(res["sightlines"]) == 1 and res["sightlines"][0]["target_callout"] == "A Lobby"
    assert "at A Main" in res["headline"] and "0–20s" in res["headline"] and "yunie" in res["headline"]
    # Explicit map filter oracle check (kills map != -> == mutant!)
    assert summarize_operator_profile(recs, weapon="all", map_name="abyss")["weapon_rounds"] == 10
    assert summarize_operator_profile(recs, weapon="all", map_name="haven")["weapon_rounds"] == 5

    # Invalid weapon gracefully falls back to operator
    res_fb = summarize_operator_profile(recs, weapon="invalid_gun")
    assert res_fb["weapon"] == "operator"
    # Empty filter returns clean None percentages
    res_emp = summarize_operator_profile(recs, team="Ghost")
    assert res_emp["weapon_rounds"] == 0 and res_emp["buy_rate_pct"] is None and res_emp["first_blood_win_pct"] is None

    # 486 filter matrix
    n = 0
    for w in ("operator", "odin", "all"):
        for tm in ("ALL", "Cloud9", "Cloud9 GC"):
            for mp in ("ALL", "abyss", "haven"):
                for sd in ("ALL", "defender", "attacker"):
                    for dv in ("ALL", "VCT Americas", "Game Changers NA"):
                        for ag in ("ALL", "yoru"):
                            out = summarize_operator_profile(recs, weapon=w, team=tm, map_name=mp, side=sd, division=dv, agent=ag)
                            assert out["weapon_rounds"] <= out["total_rounds"] or out["total_rounds"] == 0
                            n += 1
    assert n == 486


# --- 4. Anti-Strat, Self-Scouting & Markdown Briefing ---


def test_antistrat_self_scout_and_sha256_integrity() -> None:
    util = {
        "filters": {"map": "haven", "side": "defender", "phase": "0-20s", "category": "PLACEABLE"},
        "total_casts": 20, "total_clusters": 3, "quality_ok_pct": 95.0,
        "clusters": [
            {"ability": "trapwire", "ability_name": "Trapwire", "category": "PLACEABLE", "map": "haven", "side": "defender", "callout": "A Main", "phase": "0-20s", "rounds_with_cast": 10, "total_rounds": 14, "rate_pct": 71.4, "wilson_lb_pct": 45.4, "headline": "C9 Trapwire A Main"},
            {"ability": "dark-cover", "ability_name": "Dark Cover", "category": "SMOKE", "map": "haven", "side": "defender", "callout": "Mid", "phase": "0-20s", "rounds_with_cast": 12, "total_rounds": 14, "rate_pct": 85.7, "wilson_lb_pct": 60.1, "headline": "C9 Smoke Mid"},
            {"ability": "recon-bolt", "ability_name": "Recon Bolt", "category": "RECON", "map": "haven", "side": "defender", "callout": "C Long", "phase": "0-20s", "rounds_with_cast": 4, "total_rounds": 14, "rate_pct": 28.6, "wilson_lb_pct": 11.7, "headline": "C9 Recon C Long"},
        ],
    }
    op_gc = {"weapon": "operator", "weapon_rounds": 6, "total_rounds": 14, "buy_rate_pct": 42.9, "glass_cannon_pct": 50.0, "aggressive_0_20s_pct": 33.3, "first_blood_win_pct": 60.0, "headline": "Op summary"}
    opp = build_anti_strat_plan(util, op_gc, mode="opponent", target_team="NRG")
    slf = build_anti_strat_plan(util, op_gc, mode="self_c9", target_team="Cloud9")
    assert len(opp["recommendations"]) == 4
    assert opp["recommendations"][0]["kind"] == "anti_strat"
    assert opp["recommendations"][1]["risk"] == "HIGH"
    assert opp["recommendations"][2]["risk"] == "WATCH"
    assert "Odin" in opp["recommendations"][3]["prescription"]
    assert slf["recommendations"][0]["kind"] == "self_leak"
    assert slf["recommendations"][3]["kind"] == "operator_leak"
    assert opp["sha256"] != slf["sha256"] and len(opp["sha256"]) == 64

    md = render_markdown_briefing(utility_result=util, operator_result=op_gc, anti_strat=opp)
    assert "# StrataVal Tactical Briefing — NRG" in md
    assert "SHA-256" in md and "Exact landing spot is not recorded" in md

    # Aggressive Op branch
    op_agg = {**op_gc, "glass_cannon_pct": 10.0, "aggressive_0_20s_pct": 70.0}
    opp_agg = build_anti_strat_plan(util, op_agg, mode="opponent", target_team="NRG")
    assert "0–20s" in opp_agg["recommendations"][3]["prescription"]
    # Passive Op branch
    op_pas = {**op_gc, "glass_cannon_pct": 10.0, "aggressive_0_20s_pct": 20.0}
    opp_pas = build_anti_strat_plan(util, op_pas, mode="opponent", target_team="NRG")
    assert "passive" in opp_pas["recommendations"][3]["prescription"].lower()
    assert opp_pas["recommendations"][3]["phase"] == "20-40s"


def test_exact_boundary_oracles_kill_all_ast_mutants() -> None:
    # 1. Spatial aim vector & ray endpoint exact math (kills *, //, <=, +, - mutants)
    du, dv = project_aim_vector(0.00001, 0.00005, HAVEN_TF)
    assert du > 0.95 and dv < -0.15
    assert project_aim_vector(0.0, 1e-12 / HAVEN_TF.x_multiplier, HAVEN_TF) == (0.0, 0.0)
    eu, ev = infer_aim_ray_endpoint(0.5, 0.5, 0.6, 0.8, ray_length=0.1)
    assert math.isclose(eu, 0.56, abs_tol=1e-6)
    assert math.isclose(ev, 0.58, abs_tol=1e-6)
    assert infer_uncertainty_cone(0.5, 0.5, 1e-6, 0.0, ray_length=0.1) == ((0.5, 0.5), (0.5, 0.5), (0.5, 0.5))
    assert infer_uncertainty_cone(0.5, 0.5, 1.0, 0.0, ray_length=0.0) == ((0.5, 0.5), (0.5, 0.5), (0.5, 0.5))

    # 2. Anti-Strat exact category recipes & risk/operator threshold boundaries
    base_clusters = [
        {"ability": "trapwire", "ability_name": "Trapwire", "category": "PLACEABLE", "map": "haven", "side": "defender", "callout": "A Main", "phase": "0-20s", "rounds_with_cast": 4, "total_rounds": 8, "rate_pct": 50.0, "wilson_lb_pct": 50.0, "headline": "h1"},
        {"ability": "unknown-smoke", "ability_name": "Smoke", "category": "SMOKE", "map": "haven", "side": "defender", "callout": "Mid", "phase": "0-20s", "rounds_with_cast": 3, "total_rounds": 10, "rate_pct": 30.0, "wilson_lb_pct": 30.0, "headline": "h2"},
        {"ability": "unknown-recon", "ability_name": "Recon", "category": "RECON", "map": "haven", "side": "defender", "callout": "B", "phase": "0-20s", "rounds_with_cast": 2, "total_rounds": 10, "rate_pct": 20.0, "wilson_lb_pct": 29.9, "headline": "h3"},
        {"ability": "unknown-other", "ability_name": "Other", "category": "OTHER", "map": "haven", "side": "defender", "callout": "C", "phase": "0-20s", "rounds_with_cast": 3, "total_rounds": 6, "rate_pct": 50.0, "wilson_lb_pct": 50.0, "headline": "h4"},
    ]
    util_b = {"filters": {"map": "haven", "side": "defender"}, "clusters": base_clusters}
    op_none = {"weapon": "operator", "weapon_rounds": 2, "total_rounds": 10, "buy_rate_pct": 20.0, "glass_cannon_pct": 50.0, "aggressive_0_20s_pct": 60.0}
    plan_b = build_anti_strat_plan(util_b, op_none, mode="opponent", target_team="SEN")
    assert len(plan_b["recommendations"]) == 4  # op_rounds=2 excluded!
    assert "Shock Bolt" in plan_b["recommendations"][0]["prescription"]
    assert plan_b["recommendations"][0]["risk"] == "HIGH"  # lb==50.0 & rounds==4
    assert "smoke timing" in plan_b["recommendations"][1]["prescription"]
    assert plan_b["recommendations"][1]["risk"] == "MEDIUM"  # lb==30.0
    assert "anti-recon" in plan_b["recommendations"][2]["prescription"]
    assert plan_b["recommendations"][2]["risk"] == "WATCH"  # lb==29.9
    assert "suppress timing window" in plan_b["recommendations"][3]["prescription"]
    assert plan_b["recommendations"][3]["risk"] == "MEDIUM"  # lb==50.0 & rounds==3 (< 4)

    # Exact Operator boundary checks (weapon_rounds==3, gc_pct==30.0, early_pct==50.0)
    op_gc30 = {"weapon": "operator", "weapon_rounds": 3, "total_rounds": 10, "buy_rate_pct": 30.0, "glass_cannon_pct": 30.0, "aggressive_0_20s_pct": 49.9}
    p_gc30 = build_anti_strat_plan({"filters": {"map": "haven", "side": "defender"}, "clusters": []}, op_gc30, mode="opponent", target_team="SEN")
    assert len(p_gc30["recommendations"]) == 1
    assert p_gc30["recommendations"][0]["risk"] == "HIGH"
    assert "Odin" in p_gc30["recommendations"][0]["prescription"]
    assert p_gc30["recommendations"][0]["phase"] == "20-40s"

    op_ag50 = {"weapon": "operator", "weapon_rounds": 3, "total_rounds": 10, "buy_rate_pct": 30.0, "glass_cannon_pct": 29.9, "aggressive_0_20s_pct": 50.0}
    p_ag50 = build_anti_strat_plan({"filters": {"map": "haven", "side": "defender"}, "clusters": []}, op_ag50, mode="opponent", target_team="SEN")
    assert p_ag50["recommendations"][0]["risk"] == "HIGH"
    assert "0–20s" in p_ag50["recommendations"][0]["prescription"]
    assert p_ag50["recommendations"][0]["phase"] == "0-20s"

    # 3. Predictability single-bin & multi-bin exact tier boundaries
    p1 = shannon_predictability_index({"A": 1})
    p2 = shannon_predictability_index({"A": 2})
    p3 = shannon_predictability_index({"A": 3})
    assert p1["score"] == 60.0 and p1["tier"] == "MODERATE"
    assert p2["score"] == 80.0 and p2["tier"] == "CRITICAL"
    assert p3["score"] == 100.0 and p3["tier"] == "CRITICAL"
    # Multi-bin CRITICAL (>=65) & MODERATE (>=35)
    assert shannon_predictability_index({"A": 95, "B": 5})["tier"] == "CRITICAL"
    assert shannon_predictability_index({"A": 86, "B": 14})["tier"] == "MODERATE"

    # 4. v2.1 Convex Hull & velocity-derived Set Lineup / Reactive / Hybrid exact boundaries
    hull = compute_convex_hull([(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9), (0.5, 0.5), (0.5, 0.2)])
    assert len(hull) == 4 and (0.5, 0.5) not in hull
    assert compute_convex_hull([(0.2, 0.2), (0.2, 0.2)]) == [(0.2, 0.2)]
    assert compute_convex_hull([]) == []

    for stat_cnt, expected_style in ((6, "Set Lineup"), (5, "Hybrid"), (4, "Hybrid"), (3, "Reactive")):
        rec_v = {
            "team": "C9", "map": "haven", "side": "defender", "phase": "0-20s",
            "ability": "trapwire", "category": "PLACEABLE", "agent": "cypher",
            "player": "neT", "callout": "C Site", "u": 0.4, "v": 0.4,
            "casts": 10, "stationary_casts": stat_cnt, "rounds_with_cast": 8, "total_rounds": 10,
            "quality_ok_casts": 10,
        }
        out_v = query_utility_insights([rec_v], team="C9", map_name="haven", grid_size=4)
        assert out_v["clusters"][0]["cast_style"] == expected_style
        assert out_v["clusters"][0]["set_lineup_pct"] == stat_cnt * 10.0


# --- 5. Zstd Reader Bomb/Fuzz Guard (300 payloads) ---


def test_zstd_reader_300_fuzz_and_bomb_caps() -> None:
    rng = random.Random(101)  # noqa: S311
    assert _decode_json_line(b'{"ok": true}') == {"ok": True}
    assert _decode_json_line('{"ok": 1}') == {"ok": 1}
    with pytest.raises(ValueError):
        _decode_json_line(b"[1, 2, 3]")
    with pytest.raises(ValueError):
        _decode_json_line(b"x" * (MAX_LINE_BYTES + 10))
    with pytest.raises(ValueError):
        _decode_json_line("x" * (MAX_LINE_BYTES + 10))
    with pytest.raises(ValueError):
        list(_read_bounded_lines(io.BytesIO(b"a" * (MAX_LINE_BYTES + 5))))
    with pytest.raises(FileNotFoundError):
        list(stream_jsonl_zst(Path("nonexistent_feed_999.jsonl.zst")))

    with tempfile.TemporaryDirectory() as tmpdir:
        assert resolve_stl_data_dir(tmpdir) is None
        fake_csv = Path(tmpdir) / "val" / "series.csv"
        fake_csv.parent.mkdir(parents=True)
        fake_csv.write_text("series_id\n", encoding="utf-8")
        assert resolve_stl_data_dir(tmpdir) == Path(tmpdir)

    for i in range(400):
        payload = json.dumps({"idx": i, "v": rng.randint(-99, 99)}).encode("utf-8")
        assert _decode_json_line(payload)["idx"] == i
    for bad in (b"{broken", b"\xff\xfe", b"123", b'"str"', b"null"):
        with pytest.raises((ValueError, UnicodeDecodeError)):
            _decode_json_line(bad)


# --- 6. Real Aggregate Data Integrity & 250+ Live HTTP Chaos Requests ---


def test_real_aggregate_data_store_and_live_http_chaos_250_requests() -> None:
    store = StrataValStore()
    assert store.meta.get("valid_games_scanned", 0) > 0
    assert len(store.utility_records) > 100
    assert len(store.operator_records) > 10
    assert "Cloud9" in store.filter_options()["c9_teams"]
    assert "Cloud9 GC" in store.filter_options()["c9_teams"]
    assert len(store.get_map_geometry("ascent")["callouts"]) > 5

    srv, _app = create_server(host="127.0.0.1", port=0)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base = f"http://127.0.0.1:{port}"
    try:
        with closing(urllib.request.urlopen(f"{base}/health", timeout=5)) as resp:  # noqa: S310
            assert resp.status == 200
            assert resp.headers["X-Content-Type-Options"] == "nosniff"
            assert resp.headers["X-Frame-Options"] == "DENY"
            assert "default-src 'self'" in resp.headers["Content-Security-Policy"]
            hj = json.loads(resp.read().decode("utf-8"))
            assert hj["status"] == "ok" and hj["games"] > 0

        with closing(urllib.request.urlopen(f"{base}/api/briefing.md?mode=self_c9&map=haven", timeout=5)) as resp:  # noqa: S310
            assert resp.status == 200
            assert b"StrataVal Tactical Briefing" in resp.read()

        # Verify POST rejected with 405 & path traversal rejected with 403/404
        req_post = urllib.request.Request(f"{base}/api/scout", method="POST")  # noqa: S310
        with pytest.raises(urllib.error.HTTPError) as ei:
            urllib.request.urlopen(req_post, timeout=5)  # noqa: S310
        assert ei.value.code == 405
        ei.value.close()

        with pytest.raises(urllib.error.HTTPError) as ei2:
            urllib.request.urlopen(f"{base}/api/does_not_exist", timeout=5)  # noqa: S310
        assert ei2.value.code == 404
        ei2.value.close()

        with pytest.raises(urllib.error.HTTPError) as ei3:
            urllib.request.urlopen(f"{base}/../server.py", timeout=5)  # noqa: S310
        assert ei3.value.code in (403, 404)
        ei3.value.close()

        # 300 deterministic concurrent HTTP chaos calls (fast keep-alive + thread safety)
        maps = ["ascent", "haven", "lotus", "abyss", "corrode", "invalid_map"]
        modes = ["opponent", "self_c9", "self_c9_gc", "bad_mode"]
        sides = ["ALL", "defender", "attacker", "bogus"]
        phases = ["ALL", "0-20s", "20-40s", "40s+", "999s"]
        rng = random.Random(77)  # noqa: S311
        paths = [
            (
                f"/api/scout?mode={rng.choice(modes)}&map={rng.choice(maps)}"
                f"&side={rng.choice(sides)}&phase={rng.choice(phases)}"
                f"&category={rng.choice(['PLACEABLE', 'ALL', 'SMOKE', 'BAD'])}"
                f"&weapon={rng.choice(['operator', 'odin', 'all', 'bad'])}"
            )
            for _ in range(300)
        ]

        def _hit_chunk(chunk: list[str]) -> bool:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                for qpath in chunk:
                    conn.request("GET", qpath, headers={"Connection": "keep-alive"})
                    resp = conn.getresponse()
                    body = resp.read()
                    if resp.status != 200:
                        return False
                    data = json.loads(body.decode("utf-8"))
                    if not ("utility" in data and "operator" in data and "anti_strat" in data):
                        return False
                return True
            finally:
                conn.close()

        chunks = [paths[i : i + 50] for i in range(0, len(paths), 50)]
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(_hit_chunk, chunks))
        assert len(paths) == 300 and all(results)
    finally:
        srv.shutdown()
        srv.server_close()
