"""StrataVal core package — 100% Python stdlib tactical scouting engines."""

from .antistrat_engine import build_anti_strat_plan, render_markdown_briefing
from .operator_engine import classify_buy_tier, summarize_operator_profile
from .predictability_engine import (
    compare_teams_jsd,
    jensen_shannon_divergence,
    shannon_predictability_index,
    summarize_spike_plants,
)
from .spatial import (
    CalloutNode,
    HotspotCluster,
    MapTransform,
    classify_callout,
    classify_phase,
    cluster_points_greedy,
    compute_kde_grid,
    euclidean_2d,
    infer_aim_ray_endpoint,
    infer_uncertainty_cone,
    project_aim_vector,
    project_clamped,
    project_to_minimap,
)
from .utility_engine import (
    CATEGORY_LABELS,
    CATEGORY_PRIORITY,
    classify_ability,
    display_ability_name,
    normalize_ability_id,
    query_utility_insights,
    wilson_interval,
)

__all__ = [
    "CATEGORY_LABELS",
    "CATEGORY_PRIORITY",
    "CalloutNode",
    "HotspotCluster",
    "MapTransform",
    "build_anti_strat_plan",
    "classify_ability",
    "classify_buy_tier",
    "classify_callout",
    "classify_phase",
    "cluster_points_greedy",
    "compare_teams_jsd",
    "compute_kde_grid",
    "display_ability_name",
    "euclidean_2d",
    "infer_aim_ray_endpoint",
    "infer_uncertainty_cone",
    "jensen_shannon_divergence",
    "normalize_ability_id",
    "project_aim_vector",
    "project_clamped",
    "project_to_minimap",
    "query_utility_insights",
    "render_markdown_briefing",
    "shannon_predictability_index",
    "summarize_operator_profile",
    "summarize_spike_plants",
    "wilson_interval",
]
