"""Parametrized boundary smoke checks across StrataVal core contracts."""

from __future__ import annotations

import pytest

from core.operator_engine import classify_buy_tier
from core.spatial import classify_phase
from core.utility_engine import classify_ability, wilson_interval


@pytest.mark.parametrize(
    ("elapsed", "expected_phase"),
    [
        (0.0, "0-20s"),
        (19.9, "0-20s"),
        (20.0, "20-40s"),
        (39.9, "20-40s"),
        (40.0, "40s+"),
    ],
)
def test_phase_bucket_boundaries(elapsed: float, expected_phase: str) -> None:
    assert classify_phase(elapsed) == expected_phase


@pytest.mark.parametrize(
    ("ability", "expected_cat"),
    [
        ("trapwire", "PLACEABLE"),
        ("turret", "PLACEABLE"),
        ("shear", "PLACEABLE"),
        ("recon-bolt", "RECON"),
        ("dark-cover", "SMOKE"),
        ("snake-bite", "STALL"),
        ("paranoia", "FLASH"),
    ],
)
def test_priority_ability_categories(ability: str, expected_cat: str) -> None:
    assert classify_ability(ability) == expected_cat


@pytest.mark.parametrize(
    ("armor", "loadout", "weapon", "expected_tier"),
    [
        (25, 6500, "operator", "glass_cannon"),
        (50, 5100, "operator", "glass_cannon"),
        (50, 5101, "operator", "full_buy"),
        (50, 3899, "odin", "glass_cannon"),
        (50, 3900, "odin", "full_buy"),
    ],
)
def test_weapon_buy_tier_boundaries(armor: int, loadout: int, weapon: str, expected_tier: str) -> None:
    assert classify_buy_tier(armor=armor, loadout_value=loadout, weapon=weapon) == expected_tier
    p, lo, hi = wilson_interval(5, 10)
    assert 0.0 < lo < p < hi < 1.0
