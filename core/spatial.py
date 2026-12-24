"""Pure-stdlib spatial math for VALORANT minimap projection, callouts, KDE heatmaps & aim rays."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

# Exact cross-axis projection validated against official GRID map bounds and valorant-api.com:
#   u = game_y * xMultiplier + xScalarToAdd   (horizontal, [0..1], left -> right)
#   v = game_x * yMultiplier + yScalarToAdd   (vertical,   [0..1], top -> bottom)


@dataclass(frozen=True, slots=True)
class MapTransform:
    """Numeric coordinate transform for a single VALORANT map (zero copyrighted imagery)."""

    name: str
    x_multiplier: float
    y_multiplier: float
    x_scalar_to_add: float
    y_scalar_to_add: float
    callouts: tuple[CalloutNode, ...] = ()


@dataclass(frozen=True, slots=True)
class CalloutNode:
    """Named callout anchor expressed in raw game cm coordinates and normalized [0..1] space."""

    region: str
    super_region: str
    game_x: float
    game_y: float
    u: float
    v: float

    @property
    def label(self) -> str:
        sr = self.super_region.strip()
        rg = self.region.strip()
        if sr and rg and sr.lower() != "unknown" and not re.search(rf"\b{re.escape(sr)}\b", rg, re.IGNORECASE):
            return f"{sr} {rg}"
        return rg or sr or "Mid"


@dataclass(frozen=True, slots=True)
class HotspotCluster:
    """Deterministic spatial cluster representing a recurring utility or sniper position."""

    u: float
    v: float
    count: int
    callout: str
    mean_aim_du: float
    mean_aim_dv: float
    aim_samples: int


def project_to_minimap(game_x: float, game_y: float, transform: MapTransform) -> tuple[float, float]:
    """Project raw VALORANT Unreal world cm (x, y) into normalized minimap [0..1] coordinates.

    Cross-axis application (game_y -> u, game_x -> v) prevents the classic 90-degree mirror bug.
    """
    u = game_y * transform.x_multiplier + transform.x_scalar_to_add
    v = game_x * transform.y_multiplier + transform.y_scalar_to_add
    return u, v


def project_clamped(game_x: float, game_y: float, transform: MapTransform) -> tuple[float, float]:
    """Project world cm coordinates and clamp strictly into [0.0, 1.0]."""
    u, v = project_to_minimap(game_x, game_y, transform)
    return max(0.0, min(1.0, u)), max(0.0, min(1.0, v))


def project_aim_vector(view_x: float, view_y: float, transform: MapTransform) -> tuple[float, float]:
    """Convert unit 3D view direction (x, y) into a normalized 2D minimap direction vector (du, dv)."""
    du_raw = view_y * transform.x_multiplier
    dv_raw = view_x * transform.y_multiplier
    norm = math.hypot(du_raw, dv_raw)
    if norm <= 1e-12:
        return 0.0, 0.0
    return du_raw / norm, dv_raw / norm


def infer_aim_ray_endpoint(
    u: float,
    v: float,
    du: float,
    dv: float,
    ray_length: float = 0.09,
) -> tuple[float, float]:
    """Infer an advisory cast-direction ray endpoint on [0..1] canvas (NOT exact landing spot)."""
    length = max(0.0, ray_length)
    eu = max(0.0, min(1.0, u + du * length))
    ev = max(0.0, min(1.0, v + dv * length))
    return eu, ev


def infer_uncertainty_cone(
    u: float,
    v: float,
    du: float,
    dv: float,
    ray_length: float = 0.115,
    half_angle_deg: float = 18.0,
) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
    """Return 3 clamped vertices of a +/-half_angle_deg advisory throw uncertainty cone.

    Explicitly models directional spread rather than claiming deterministic landing spots.
    """
    norm = math.hypot(du, dv)
    su = max(0.0, min(1.0, u))
    sv = max(0.0, min(1.0, v))
    if norm <= 1e-6 or ray_length <= 0.0:
        return (su, sv), (su, sv), (su, sv)
    ux, uy = du / norm, dv / norm
    rad = math.radians(max(1.0, min(60.0, half_angle_deg)))
    c, s = math.cos(rad), math.sin(rad)
    lu = max(0.0, min(1.0, su + (ux * c - uy * s) * ray_length))
    lv = max(0.0, min(1.0, sv + (ux * s + uy * c) * ray_length))
    ru = max(0.0, min(1.0, su + (ux * c + uy * s) * ray_length))
    rv = max(0.0, min(1.0, sv + (-ux * s + uy * c) * ray_length))
    return (round(su, 4), round(sv, 4)), (round(lu, 4), round(lv, 4)), (round(ru, 4), round(rv, 4))


def euclidean_2d(u1: float, v1: float, u2: float, v2: float) -> float:
    """Flat Euclidean distance in normalized 2D map coordinates (never Haversine)."""
    return math.hypot(u1 - u2, v1 - v2)


def compute_convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Compute counter-clockwise 2D convex hull via Andrew's Monotone Chain (pure stdlib).

    Used to outline the playable CAD map footprint strictly from numeric callout nodes.
    """
    uniq = sorted({(round(max(0.0, min(1.0, float(u))), 4), round(max(0.0, min(1.0, float(v))), 4)) for u, v in points})
    if len(uniq) <= 2:
        return uniq

    def _cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in uniq:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(uniq):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def classify_callout(u: float, v: float, callouts: tuple[CalloutNode, ...]) -> str:
    """Return the nearest official callout label using flat Euclidean distance."""
    if not callouts:
        return "Map Zone"
    best = min(callouts, key=lambda c: (c.u - u) * (c.u - u) + (c.v - v) * (c.v - v))
    return best.label


def classify_phase(elapsed_sec: float) -> str:
    """Bucket post-barrier-drop round seconds into tactical coaching phases."""
    if elapsed_sec < 20.0:
        return "0-20s"
    if elapsed_sec < 40.0:
        return "20-40s"
    return "40s+"


def compute_kde_grid(
    points: list[tuple[float, float]],
    grid_size: int = 24,
    bandwidth: float = 0.075,
) -> list[list[float]]:
    """Compute a normalized Gaussian KDE density matrix over [0..1] x [0..1] (row=v, col=u)."""
    if grid_size <= 0:
        raise ValueError("grid_size must be positive")
    if bandwidth <= 0.0:
        raise ValueError("bandwidth must be positive")
    grid = [[0.0 for _ in range(grid_size)] for _ in range(grid_size)]
    if not points:
        return grid

    inv_two_sig2 = 1.0 / (2.0 * bandwidth * bandwidth)
    step = 1.0 / grid_size
    max_val = 0.0
    if len(points) > 64:
        # O(N + G^2 * R) separable 2D Gaussian convolution over binned histogram
        hist = [[0.0 for _ in range(grid_size)] for _ in range(grid_size)]
        for pu, pv in points:
            c = min(grid_size - 1, max(0, int(pu * grid_size)))
            r = min(grid_size - 1, max(0, int(pv * grid_size)))
            hist[r][c] += 1.0
        radius = min(grid_size - 1, max(1, int(math.ceil(3.0 * bandwidth * grid_size))))
        kernel = [math.exp(-((d * step) ** 2) * inv_two_sig2) for d in range(-radius, radius + 1)]
        tmp = [[0.0 for _ in range(grid_size)] for _ in range(grid_size)]
        for r in range(grid_size):
            src = hist[r]
            dst = tmp[r]
            for c in range(grid_size):
                val = src[c]
                if val == 0.0:
                    continue
                for k_col in range(max(0, c - radius), min(grid_size, c + radius + 1)):
                    dst[k_col] += val * kernel[k_col - c + radius]
        for r in range(grid_size):
            r0 = max(0, r - radius)
            r1 = min(grid_size, r + radius + 1)
            for c in range(grid_size):
                val = tmp[r][c]
                if val == 0.0:
                    continue
                for k_row in range(r0, r1):
                    nv = grid[k_row][c] + val * kernel[k_row - r + radius]
                    grid[k_row][c] = nv
                    if nv > max_val:
                        max_val = nv
    else:
        for r in range(grid_size):
            cy = (r + 0.5) * step
            row = grid[r]
            for c in range(grid_size):
                cx = (c + 0.5) * step
                acc = 0.0
                for pu, pv in points:
                    d2 = (pu - cx) * (pu - cx) + (pv - cy) * (pv - cy)
                    if d2 <= 9.0 * bandwidth * bandwidth:
                        acc += math.exp(-d2 * inv_two_sig2)
                row[c] = acc
                if acc > max_val:
                    max_val = acc

    if max_val > 0.0:
        for r in range(grid_size):
            row = grid[r]
            for c in range(grid_size):
                row[c] = round(row[c] / max_val, 4)
    return grid


def cluster_points_greedy(
    points: list[dict[str, Any]],
    radius: float = 0.065,
    min_count: int = 2,
    callouts: tuple[CalloutNode, ...] = (),
) -> list[HotspotCluster]:
    """Deterministic greedy-seed spatial clustering suited for sparse esports round samples.

    Each input dict supports keys: ``u``, ``v``, optional ``w`` (weight/count), ``du``, ``dv``.
    """
    if radius <= 0.0:
        raise ValueError("radius must be positive")
    if not points:
        return []

    buckets: list[dict[str, Any]] = []
    # Sort deterministically so clustering never depends on dict/set insertion order
    ordered = sorted(points, key=lambda p: (round(float(p["u"]), 5), round(float(p["v"]), 5)))
    for pt in ordered:
        u = float(pt["u"])
        v = float(pt["v"])
        w = max(1, int(pt.get("w", 1)))
        du = float(pt.get("du", 0.0))
        dv = float(pt.get("dv", 0.0))
        has_aim = math.hypot(du, dv) > 1e-6

        best_idx = -1
        best_dist = radius
        for idx, b in enumerate(buckets):
            cu = b["su"] / b["w"]
            cv = b["sv"] / b["w"]
            d = euclidean_2d(u, v, cu, cv)
            if d <= best_dist:
                best_dist = d
                best_idx = idx

        if best_idx >= 0:
            b = buckets[best_idx]
            b["su"] += u * w
            b["sv"] += v * w
            b["w"] += w
            if has_aim:
                b["sdu"] += du * w
                b["sdv"] += dv * w
                b["aim_w"] += w
        else:
            buckets.append(
                {
                    "su": u * w,
                    "sv": v * w,
                    "w": w,
                    "sdu": du * w if has_aim else 0.0,
                    "sdv": dv * w if has_aim else 0.0,
                    "aim_w": w if has_aim else 0,
                }
            )

    clusters: list[HotspotCluster] = []
    for b in buckets:
        if b["w"] < min_count:
            continue
        cu = b["su"] / b["w"]
        cv = b["sv"] / b["w"]
        if b["aim_w"] > 0:
            adu = b["sdu"] / b["aim_w"]
            adv = b["sdv"] / b["aim_w"]
            an = math.hypot(adu, adv)
            if an > 1e-6:
                adu, adv = adu / an, adv / an
            else:
                adu, adv = 0.0, 0.0
        else:
            adu, adv = 0.0, 0.0
        label = classify_callout(cu, cv, callouts)
        clusters.append(
            HotspotCluster(
                u=round(cu, 4),
                v=round(cv, 4),
                count=b["w"],
                callout=label,
                mean_aim_du=round(adu, 4),
                mean_aim_dv=round(adv, 4),
                aim_samples=b["aim_w"],
            )
        )
    clusters.sort(key=lambda c: (-c.count, c.callout, c.u, c.v))
    return clusters
