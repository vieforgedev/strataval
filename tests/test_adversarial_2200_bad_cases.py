"""Dedicated 2,200+ Adversarial Bad-Case Test Suite (11 Failure Families x 200 Scenarios).

Covers hostile Unicode/BiDi spoofing, double-encoded path traversal, CRLF/Markdown injection,
NaN/Infinity telemetry poisons, JSON bomb & truncated UTF-8 streams, out-of-bounds spatial math,
degenerate Wilson/Win Lift inputs, Shannon Entropy & JSD mathematical edge invariants,
Operator economy boundary fuzzing, disallowed HTTP verbs / 414 URI overflow, and
concurrent Keep-Alive multi-param chaos.
"""

from __future__ import annotations

import http.client
import io
import json
import math
import random
import threading
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import pytest

from core.antistrat_engine import build_anti_strat_plan, render_markdown_briefing
from core.operator_engine import classify_buy_tier, summarize_operator_profile
from core.predictability_engine import (
    compare_teams_jsd,
    jensen_shannon_divergence,
    shannon_predictability_index,
    summarize_spike_plants,
)
from core.spatial import (
    CalloutNode,
    MapTransform,
    classify_callout,
    classify_phase,
    cluster_points_greedy,
    compute_convex_hull,
    compute_kde_grid,
    infer_aim_ray_endpoint,
    infer_uncertainty_cone,
    project_aim_vector,
    project_clamped,
)
from core.utility_engine import query_utility_insights, wilson_interval
from core.zstd_reader import MAX_LINE_BYTES, _decode_json_line, _read_bounded_lines
from server import MAX_PARAM_LEN, MAX_QUERY_LEN, _is_unsafe_static_path, create_server, sanitize_param

ASCENT_TF = MapTransform(
    name="ascent",
    x_multiplier=7.0e-5,
    y_multiplier=-7.0e-5,
    x_scalar_to_add=0.813895,
    y_scalar_to_add=0.573242,
    callouts=(
        CalloutNode("Main", "A", 4000.0, -7000.0, 0.3239, 0.2932),
        CalloutNode("Main", "B", -2000.0, -9000.0, 0.1839, 0.7132),
        CalloutNode("Market", "Mid", 1000.0, -5000.0, 0.4639, 0.5032),
    ),
)


@pytest.fixture(scope="module")
def live_server_port() -> Generator[int, None, None]:
    srv, _app = create_server(host="127.0.0.1", port=0)
    port = int(srv.server_address[1])
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        yield port
    finally:
        srv.shutdown()
        srv.server_close()


# --- Family 1: Unicode BiDi, Zero-Width, Control Char & NFKC Spoofing (200 bad cases) ---


def test_family01_unicode_bidi_and_spoofing_200_bad_cases() -> None:
    rng = random.Random(1001)  # noqa: S311
    hostile_tokens = [
        "\u202e", "\u202d", "\u202a", "\u202b", "\u202c", "\u2066", "\u2067", "\u2068", "\u2069",
        "\u200b", "\u200c", "\u200d", "\u200e", "\u200f", "\ufeff", "\u00ad", "\u061c",
        "\x00", "\r", "\n", "\x1b", "\x7f",
    ]
    checked = 0
    for i in range(200):
        tok1 = hostile_tokens[i % len(hostile_tokens)]
        tok2 = rng.choice(hostile_tokens)
        if i % 4 == 0:
            raw = f"{tok1}{tok2}"
            assert sanitize_param(raw, default="ALL") == "ALL"
        elif i % 4 == 1:
            raw = f"{tok1}Cloud9{tok2}"
            cleaned = sanitize_param(raw, default="ALL")
            assert cleaned == "Cloud9"
            assert all(t not in cleaned for t in hostile_tokens)
        elif i % 4 == 2:
            raw = "A" * (MAX_PARAM_LEN + 1 + (i % 50))
            assert sanitize_param(raw, default="ALL") == "ALL"
        else:
            # Fullwidth NFKC spoofing of NaN/Infinity or traversal
            raw = rng.choice(["\uff2e\uff41\uff2e", "\uff29\uff4e\uff46", "\uff0b\uff49\uff4e\uff46\uff49\uff4e\uff49\uff54\uff59", f"{tok1}nan{tok2}"])
            assert sanitize_param(raw, default="ALL") == "ALL"
        checked += 1
    assert checked == 200


# --- Family 2: Path Traversal, Double-Encoding, Backslash & Drive Letters (200 bad cases) ---


def test_family02_path_traversal_200_bad_cases() -> None:
    patterns = [
        "/../server.py",
        "/%2e%2e/server.py",
        "/%252e%252e/server.py",
        "/%2e%2e%2fcore/data_store.py",
        "/..\\server.py",
        "/..%5cserver.py",
        "/%252e%252e%255csecrets.env",
        "/index.html%00.png",
        "/index.html\x00.js",
        "/C:/Windows/System32/drivers/etc/hosts",
        "/D:/Hackathon_Strike_Lab/AGENTS.md",
        "/\u202eindex.html",
        "/\uff0e\uff0e/server.py",
        "/%ef%bc%8e%ef%bc%8e/server.py",
        "/static/../../pyproject.toml",
        "/..;/server.py",
    ]
    checked = 0
    for i in range(200):
        base = patterns[i % len(patterns)]
        variant = f"{base}?v={i}" if i % 3 == 0 else (f"/sub{i % 7}{base}" if i % 3 == 1 else base)
        assert _is_unsafe_static_path(variant) is True, f"Failed to block hostile path: {variant!r}"
        checked += 1
    assert checked == 200
    assert _is_unsafe_static_path("/index.html") is False
    assert _is_unsafe_static_path("/app.js") is False


# --- Family 3: CRLF Header Splitting & Markdown Briefing Injection (200 bad cases) ---


def test_family03_crlf_and_markdown_injection_200_bad_cases(live_server_port: int) -> None:
    payloads = [
        "Team\r\nSet-Cookie: pwn=1",
        "Team%0d%0aX-Injected: evil",
        "../../evil\r\nLocation: https://evil.test",
        "Cloud9\"; filename=\"evil.exe",
        "<script>alert(1)</script>",
        "$(whoami)`id`",
        "Team\u202eEvil\x00",
        "A" * 120,
    ]
    conn = http.client.HTTPConnection("127.0.0.1", live_server_port, timeout=5)
    checked = 0
    try:
        for i in range(200):
            bad_team = payloads[i % len(payloads)] + f"_{i}"
            q = quote(bad_team, safe="")
            conn.request("GET", f"/api/briefing.md?team={q}&map=ascent", headers={"Connection": "keep-alive"})
            resp = conn.getresponse()
            body = resp.read().decode("utf-8")
            assert resp.status == 200
            cd = resp.getheader("Content-Disposition") or ""
            assert "\r" not in cd and "\n" not in cd
            assert resp.getheader("Set-Cookie") is None
            assert resp.getheader("X-Injected") is None
            assert "StrataVal Tactical Briefing" in body
            checked += 1
    finally:
        conn.close()
    assert checked == 200


# --- Family 4: NaN / Infinity / Non-Finite JSON & Param Poisoning (200 bad cases) ---


def test_family04_nonfinite_json_and_params_200_bad_cases() -> None:
    bad_json_tokens = ["NaN", "-NaN", "Infinity", "-Infinity", "1e9999", "-1e9999"]
    checked = 0
    for i in range(200):
        tok = bad_json_tokens[i % len(bad_json_tokens)]
        if i % 2 == 0:
            raw = f'{{"idx": {i}, "val": {tok}}}'.encode()
            with pytest.raises(ValueError):
                _decode_json_line(raw)
        else:
            # Query param sanitizer rejects all NaN/Inf spellings
            assert sanitize_param(tok, default="ALL") == "ALL"
            assert sanitize_param(tok.lower(), default="ALL") == "ALL"
        checked += 1
    assert checked == 200


# --- Family 5: Malformed JSON, Truncated UTF-8, Type Confusion & Line Bomb (200 bad cases) ---


def test_family05_zstd_reader_bombs_and_corrupt_streams_200_bad_cases() -> None:
    rng = random.Random(5005)  # noqa: S311
    corrupt_samples = [
        b"",
        b"{",
        b"}",
        b"[1, 2, 3]",
        b'"plain-string"',
        b"42",
        b"true",
        b"null",
        b"\xff\xfe\xfd",
        b'{"a": "\xed\xa0\x80"}',
        b'{"unterminated": "abc',
        b'{"dup": 1, }',
    ]
    checked = 0
    for i in range(200):
        if i < 180:
            raw = corrupt_samples[i % len(corrupt_samples)] + (b" " * (i % 4))
            if raw.strip() == b"":
                with pytest.raises(ValueError):
                    _decode_json_line(raw)
            else:
                with pytest.raises((ValueError, UnicodeDecodeError)):
                    _decode_json_line(raw)
        elif i < 195:
            # Oversized line bomb exceeding MAX_LINE_BYTES
            with pytest.raises(ValueError):
                _decode_json_line(b"{" + b"x" * (MAX_LINE_BYTES + (i - 179)))
        else:
            # Bounded stream reader must refuse line > cap without OOM
            cap = 64 + rng.randint(0, 64)
            with pytest.raises(ValueError):
                list(_read_bounded_lines(io.BytesIO(b"z" * (cap + 5)), max_line_bytes=cap))
        checked += 1
    assert checked == 200


# --- Family 6: Extreme Spatial Coordinates, Bad Radii & Uncertainty Cones (200 bad cases) ---


def test_family06_spatial_and_uncertainty_cone_200_bad_cases() -> None:
    rng = random.Random(6006)  # noqa: S311
    checked = 0
    for i in range(200):
        if i < 100:
            gx = rng.choice([-1e9, -1e6, 0.0, 1e6, 1e9, rng.uniform(-500000, 500000)])
            gy = rng.choice([-1e9, -1e6, 0.0, 1e6, 1e9, rng.uniform(-500000, 500000)])
            u, v = project_clamped(gx, gy, ASCENT_TF)
            assert 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0
            du, dv = project_aim_vector(rng.uniform(-1e6, 1e6), rng.uniform(-1e6, 1e6), ASCENT_TF)
            eu, ev = infer_aim_ray_endpoint(u, v, du, dv, ray_length=rng.uniform(-5.0, 5.0))
            assert 0.0 <= eu <= 1.0 and 0.0 <= ev <= 1.0
            # Uncertainty cone must always stay strictly inside [0, 1]^2 even for wild angles/lengths
            cone = infer_uncertainty_cone(
                u,
                v,
                du,
                dv,
                ray_length=rng.uniform(-1.0, 2.0),
                half_angle_deg=rng.uniform(-90.0, 360.0),
            )
            assert len(cone) == 3
            for cu, cv in cone:
                assert 0.0 <= cu <= 1.0 and 0.0 <= cv <= 1.0
            # Convex hull on extreme out-of-bounds points must always clamp strictly into [0, 1]^2
            h_pts = compute_convex_hull([(gx, gy), (u, v), (eu, ev), (-2.0, 2.0)])
            assert all(0.0 <= hu <= 1.0 and 0.0 <= hv <= 1.0 for hu, hv in h_pts)
        elif i < 150:
            # Degenerate zero-vector aim cones & negative phase times
            u_in = rng.uniform(-5.0, 5.0)
            v_in = rng.uniform(-5.0, 5.0)
            cone = infer_uncertainty_cone(u_in, v_in, 0.0, 0.0, ray_length=0.12)
            assert cone[0] == cone[1] == cone[2]
            assert 0.0 <= cone[0][0] <= 1.0 and 0.0 <= cone[0][1] <= 1.0
            assert classify_phase(-rng.uniform(0.0, 1000.0)) == "0-20s"
            assert classify_callout(u_in, v_in, ()) == "Map Zone"
        else:
            # Invalid KDE / clustering params must raise ValueError cleanly
            if i % 3 == 0:
                with pytest.raises(ValueError):
                    compute_kde_grid([(0.5, 0.5)], grid_size=-(i - 149))
            elif i % 3 == 1:
                with pytest.raises(ValueError):
                    compute_kde_grid([(0.5, 0.5)], bandwidth=-0.01 * (i - 149))
            else:
                with pytest.raises(ValueError):
                    cluster_points_greedy([{"u": 0.5, "v": 0.5}], radius=-0.01 * (i - 149))
        checked += 1
    assert checked == 200


# --- Family 7: Malformed / Negative / k>n Wilson & Win Lift Utility Inputs (200 bad cases) ---


def test_family07_wilson_and_utility_bad_records_200_bad_cases() -> None:
    rng = random.Random(7007)  # noqa: S311
    checked = 0
    for _i in range(200):
        k = rng.randint(-50, 200)
        n = rng.randint(-20, 100)
        p, lo, hi = wilson_interval(k, n)
        assert 0.0 <= lo <= p <= hi <= 1.0
        assert math.isfinite(p) and math.isfinite(lo) and math.isfinite(hi)

        # Query utility with corrupted / extreme Win Lift & zero-round rows
        bad_rec = {
            "division": "VCT Americas",
            "team": "BadTeam",
            "map": "ascent",
            "side": "defender",
            "phase": "0-20s",
            "ability": "trapwire",
            "category": "PLACEABLE",
            "agent": "cypher",
            "player": "bot",
            "callout": "A Main",
            "u": rng.uniform(-2.0, 3.0),
            "v": rng.uniform(-2.0, 3.0),
            "casts": max(0, rng.randint(-5, 10)),
            "rounds_with_cast": max(0, rng.randint(-3, 15)),
            "total_rounds": rng.randint(-5, 10),
            "round_wins": rng.randint(-5, 30),
            "team_round_wins": rng.randint(-5, 30),
            "quality_ok_casts": rng.randint(0, 10),
            "patch": "10.09",
            "comp": "cypher-jett-omen-sova-viper",
            "eco_tier": "full_buy",
        }
        res = query_utility_insights([bad_rec], team="BadTeam", map_name="ascent", grid_size=4)
        for cl in res["clusters"]:
            assert 0.0 <= cl["wilson_lb_pct"] <= cl["rate_pct"] <= cl["wilson_ub_pct"] <= 100.0
            if cl["win_lift_pct"] is not None:
                assert -100.0 <= cl["win_lift_pct"] <= 100.0
        checked += 1
    assert checked == 200


# --- Family 8: Shannon Entropy, JSD Symmetry/Bounds & Plant Degenerates (200 bad cases) ---


def test_family08_predictability_jsd_and_plants_200_bad_cases() -> None:
    rng = random.Random(8008)  # noqa: S311
    checked = 0
    for i in range(200):
        if i < 40:
            # All-zero or negative counts -> NO_DATA cleanly
            bad_counts = {f"Z{j}": -rng.randint(0, 10) for j in range(1, 5)}
            pr = shannon_predictability_index(bad_counts)
            assert pr["score"] is None and pr["tier"] == "NO_DATA" and pr["bins"] == 0
            assert jensen_shannon_divergence({k: float(v) for k, v in bad_counts.items()}, {"A": 5.0}) == 0.0
        elif i < 80:
            # Single-bin counts (1..10 samples)
            n_samp = (i % 10) + 1
            pr = shannon_predictability_index({"A Main": n_samp})
            assert pr["bins"] == 1 and pr["entropy_bits"] == 0.0
            assert 60.0 <= pr["score"] <= 100.0
            assert pr["tier"] == ("CRITICAL" if pr["score"] >= 80.0 else "MODERATE")
        elif i < 160:
            # Random distributions: verify strict JSD mathematical axioms:
            # 0 <= JSD(P, Q) <= 1, JSD(P, Q) == JSD(Q, P), JSD(P, P) == 0
            p_dist = {f"C{j}": float(rng.randint(0, 40)) for j in range(6)}
            q_dist = {f"C{j}": float(rng.randint(0, 40)) for j in range(6)}
            jsd_pq = jensen_shannon_divergence(p_dist, q_dist)
            jsd_qp = jensen_shannon_divergence(q_dist, p_dist)
            jsd_pp = jensen_shannon_divergence(p_dist, p_dist)
            assert 0.0 <= jsd_pq <= 1.0
            assert jsd_pq == jsd_qp
            assert jsd_pp == 0.0
            pr = shannon_predictability_index({k: int(v) for k, v in p_dist.items()})
            if pr["score"] is not None:
                assert 0.0 <= pr["score"] <= 100.0
        else:
            # Spike plant summarization with negative / zero / mismatched sides
            recs = [
                {"team": "T1", "map": "ascent", "side": "attacker", "callout": "A Site", "plants": rng.randint(-3, 8), "wins": rng.randint(0, 10), "u": 0.3, "v": 0.3, "patch": "10.09", "division": "VCT Americas"},
                {"team": "T1", "map": "ascent", "side": "defender", "callout": "B Site", "plants": rng.randint(-3, 8), "wins": rng.randint(0, 10), "u": 0.7, "v": 0.7, "patch": "10.09", "division": "VCT Americas"},
            ]
            ps = summarize_spike_plants(recs, team="T1", map_name="ascent")
            if ps["postplant_win_pct"] is not None:
                assert ps["attacker_plants"] > 0
            for hs in ps["hotspots"]:
                assert 0.0 <= hs["wilson_lb_pct"] <= hs["win_pct"] <= 100.0
        checked += 1
    assert checked == 200

    # Disjoint support JSD must equal exactly 1.0 (kills log-base & 0.5 factor mutants!)
    assert jensen_shannon_divergence({"A": 10.0}, {"B": 10.0}) == 1.0
    # Uniform multi-bin predictability must equal 0.0 (kills entropy sign/norm mutants!)
    uni = shannon_predictability_index({"A": 10, "B": 10, "C": 10, "D": 10})
    assert uni["score"] == 0.0 and uni["entropy_bits"] == 2.0 and uni["max_bits"] == 2.0 and uni["tier"] == "BALANCED"

    # Compare teams JSD with high divergence vs mirror vs empty
    u_recs = [
        {"team": "Alpha", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "A Main", "phase": "0-20s", "casts": 20},
        {"team": "Beta", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "B Main", "phase": "40s+", "casts": 20},
        {"team": "Mirror", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "A Main", "phase": "0-20s", "casts": 20},
    ]
    c_hi = compare_teams_jsd(u_recs, team_a="Alpha", team_b="Beta", map_name="ascent")
    assert c_hi["callout_jsd"] == 1.0 and c_hi["phase_jsd"] == 1.0 and "High tactical divergence" in c_hi["summary"]
    c_mir = compare_teams_jsd(u_recs, team_a="Alpha", team_b="Mirror", map_name="ascent")
    assert c_mir["callout_jsd"] == 0.0 and "Mirror-style" in c_mir["summary"]
    c_emp = compare_teams_jsd(u_recs, team_a="Alpha", team_b="Ghost", map_name="ascent")
    assert "Insufficient" in c_emp["summary"]

    # Exact moderate JSD band & utility v2.0 patch/comp/eco_tier/win_lift_pct & cone geometry proofs
    mod_recs = [
        {"team": "T1", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "A Main", "phase": "0-20s", "casts": 15},
        {"team": "T1", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "B Main", "phase": "0-20s", "casts": 5},
        {"team": "T2", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "A Main", "phase": "0-20s", "casts": 4},
        {"team": "T2", "map": "ascent", "side": "defender", "category": "PLACEABLE", "callout": "B Main", "phase": "0-20s", "casts": 16},
    ]
    c_mod = compare_teams_jsd(mod_recs, team_a="T1", team_b="T2", map_name="ascent")
    assert 0.20 <= c_mod["callout_jsd"] < 0.45 and "Moderate spatial divergence" in c_mod["summary"]

    # Exact uncertainty cone geometry check (symmetry around +u axis)
    origin, left_v, right_v = infer_uncertainty_cone(0.5, 0.5, 1.0, 0.0, ray_length=0.1, half_angle_deg=30.0)
    assert origin == (0.5, 0.5)
    assert math.isclose(left_v[0], 0.5 + 0.1 * math.cos(math.radians(30.0)), abs_tol=1e-3)
    assert math.isclose(left_v[1], 0.5 + 0.1 * math.sin(math.radians(30.0)), abs_tol=1e-3)
    assert math.isclose(right_v[0], left_v[0], abs_tol=1e-4)
    assert math.isclose(right_v[1], 0.5 - 0.1 * math.sin(math.radians(30.0)), abs_tol=1e-3)

    # Exact win_lift_pct & patch/comp/eco_tier filtering
    lift_recs = [
        {
            "division": "VCT Americas", "team": "Cloud9", "map": "haven", "side": "defender",
            "phase": "0-20s", "ability": "trapwire", "category": "PLACEABLE", "agent": "cypher",
            "player": "neT", "callout": "A Main", "u": 0.34, "v": 0.49,
            "casts": 10, "rounds_with_cast": 10, "total_rounds": 20, "round_wins": 8, "team_round_wins": 10,
            "quality_ok_casts": 10, "patch": "10.09", "comp": "cypher-jett-omen-sova-viper", "eco_tier": "full_buy",
        },
        {
            "division": "VCT Americas", "team": "Cloud9", "map": "haven", "side": "defender",
            "phase": "0-20s", "ability": "trapwire", "category": "PLACEABLE", "agent": "cypher",
            "player": "neT", "callout": "A Main", "u": 0.34, "v": 0.49,
            "casts": 5, "rounds_with_cast": 5, "total_rounds": 10, "round_wins": 2, "team_round_wins": 5,
            "quality_ok_casts": 5, "patch": "10.04", "comp": "breach-jett-omen-sova-vyse", "eco_tier": "pistol",
        },
    ]
    r_filt = query_utility_insights(
        lift_recs, team="Cloud9", map_name="haven", patch="10.09",
        comp="cypher-jett-omen-sova-viper", eco_tier="full_buy", grid_size=4,
    )
    assert len(r_filt["clusters"]) == 1
    assert r_filt["clusters"][0]["round_win_pct"] == 80.0
    assert r_filt["clusters"][0]["baseline_win_pct"] == 50.0
    assert r_filt["clusters"][0]["win_lift_pct"] == 30.0
    assert "Win Lift +30.0%" in r_filt["clusters"][0]["headline"]


# --- Family 9: Operator / Odin Economy Boundary & Empty Anti-Strat Fuzz (200 bad cases) ---


def test_family09_operator_and_antistrat_200_bad_cases() -> None:
    rng = random.Random(9009)  # noqa: S311
    checked = 0
    for i in range(200):
        armor = rng.choice([-10, 0, 24, 25, 26, 49, 50, 100])
        loadout = rng.choice([-500, 0, 3899, 3900, 4700, 5100, 5101, 9000])
        wpn = rng.choice(["operator", "odin", "UNKNOWN", ""])
        tier = classify_buy_tier(armor=armor, loadout_value=loadout, weapon=wpn)
        assert tier in ("glass_cannon", "full_buy", "light_shield")

        # Missing optional keys & zero denominators in operator records
        rec = {
            "team": "FuzzTeam",
            "map": "ascent",
            "side": "defender",
            "weapon": "operator" if i % 2 == 0 else "odin",
            "player": f"p{i % 5}",
            "agent": "jett",
            "weapon_rounds": rng.randint(0, 5),
            "total_rounds": rng.randint(0, 5),
            "glass_cannon_rounds": rng.randint(0, 5),
            "full_buy_rounds": rng.randint(0, 5),
            "kills": rng.randint(0, 10),
            "first_kills": rng.randint(0, 3),
            "first_deaths": rng.randint(0, 3),
            "transfers": [{"from": "p0", "to": "p0", "count": 3}, {"from": "", "to": "p1", "count": 2}],
        }
        op = summarize_operator_profile([rec], weapon="all", team="FuzzTeam")
        assert op["top_transfers"] == []
        anti = build_anti_strat_plan(
            {"filters": {"map": "ascent", "side": "defender"}, "clusters": [], "total_casts": 0, "total_clusters": 0},
            op,
            mode="opponent",
            target_team="FuzzTeam",
        )
        assert len(anti["timeout_checklist"]) >= 1
        assert len(anti["sha256"]) == 64
        md = render_markdown_briefing(
            utility_result={"filters": {"map": "ascent"}, "clusters": [], "total_casts": 0, "total_clusters": 0},
            operator_result=op,
            anti_strat=anti,
        )
        assert "3-Bullet Timeout Checklist" in md
        checked += 1
    assert checked == 200


# --- Family 10: Disallowed HTTP Verbs, 414 Oversized URIs, Traversal & 404 (200 bad cases) ---


def test_family10_http_hardening_200_bad_cases(live_server_port: int) -> None:
    conn = http.client.HTTPConnection("127.0.0.1", live_server_port, timeout=5)
    verbs = ["POST", "PUT", "DELETE", "PATCH"]
    checked = 0
    try:
        for i in range(200):
            if i < 80:
                verb = verbs[i % len(verbs)]
                conn.request(verb, f"/api/scout?id={i}", body=b"{}", headers={"Connection": "keep-alive"})
                resp = conn.getresponse()
                resp.read()
                assert resp.status == 405
            elif i < 130:
                # Oversized URI > MAX_QUERY_LEN -> 414
                long_path = "/api/scout?team=" + ("X" * (MAX_QUERY_LEN + 10 + (i - 80)))
                conn.request("GET", long_path, headers={"Connection": "keep-alive"})
                resp = conn.getresponse()
                resp.read()
                assert resp.status == 414
            elif i < 170:
                # Hostile static path traversal -> 403
                bad_p = "/%252e%252e/server.py" if i % 2 == 0 else f"/../core/spatial.py?k={i}"
                conn.request("GET", bad_p, headers={"Connection": "keep-alive"})
                resp = conn.getresponse()
                resp.read()
                assert resp.status in (403, 404)
            else:
                # Unknown API endpoint -> 404
                conn.request("GET", f"/api/nonexistent_v2_{i}", headers={"Connection": "keep-alive"})
                resp = conn.getresponse()
                resp.read()
                assert resp.status == 404
            checked += 1
    finally:
        conn.close()
    assert checked == 200


# --- Family 11: Concurrent Multi-Param Hostile Chaos Queries (200 bad cases) ---


def test_family11_concurrent_chaos_all_15_params_200_bad_cases(live_server_port: int) -> None:
    rng = random.Random(11011)  # noqa: S311
    hostile_vals = [
        "ALL", "Cloud9", "Cloud9 GC", "NaN", "Infinity", "-inf",
        "%2e%2e", "A" * 95, "10.09", "bad_eco", "pistol", "eco_half", "full_buy",
        "bad_comp", "defender", "attacker", "0-20s", "999s", "PLACEABLE", "RECON", "BADCAT",
    ]
    paths: list[str] = []
    for _ in range(200):
        qs = "&".join(
            f"{k}={quote(rng.choice(hostile_vals), safe='')}"
            for k in (
                "mode", "team", "compare_team", "map", "side", "phase", "category",
                "agent", "player", "ability", "weapon", "division", "patch", "comp", "eco_tier",
            )
        )
        paths.append(f"/api/scout?{qs}")

    def _run_chunk(chunk: list[str]) -> bool:
        conn = http.client.HTTPConnection("127.0.0.1", live_server_port, timeout=5)
        try:
            for p in chunk:
                conn.request("GET", p, headers={"Connection": "keep-alive"})
                resp = conn.getresponse()
                raw = resp.read()
                if resp.status != 200:
                    return False
                data = json.loads(raw.decode("utf-8"))
                if not all(k in data for k in ("utility", "operator", "predictability", "comparison", "plants", "anti_strat")):
                    return False
            return True
        finally:
            conn.close()

    chunks = [paths[i : i + 40] for i in range(0, len(paths), 40)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        outcomes = list(pool.map(_run_chunk, chunks))
    assert len(paths) == 200 and all(outcomes)
