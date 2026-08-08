from __future__ import annotations

import math


def robust_deviation_score(
    value: float,
    baseline_median: float,
    baseline_mad: float,
    mad_floor: float,
) -> float:
    """Explainable station-baseline deviation; not a regulatory exceedance score."""
    scale = max(abs(baseline_mad), mad_floor)
    return 0.67448975 * (value - baseline_median) / scale


def is_priority_signal(score: float, threshold: float = 5.0) -> bool:
    return math.isfinite(score) and abs(score) >= threshold
