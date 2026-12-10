"""Retraining and promotion rules, with candidates that pass and fail."""

import pytest
from promotion import Champion, Gates, should_promote, should_retrain

GATES = Gates(max_mae=7_000, min_relative_improvement=0.01, max_relative_degradation=0.05)
CHAMPION = Champion(version="3", dataset_version="data-v1", recorded_mae=6_000, comparable=True)


@pytest.mark.parametrize(
    "candidate_mae, champion_mae, promote",
    [
        (5_889, 6_027, True),    # 2.3% better: passes
        (5_940, 6_000, True),    # exactly 1.0% better: passes at the boundary
        (5_950, 6_000, False),   # 0.83% better: below the minimum improvement
        (6_000, 6_000, False),   # identical: no improvement
        (6_500, 6_000, False),   # worse than the champion
        (7_001, None, False),    # first release but above the quality floor
        (6_900, None, True),     # first release within the floor
        (6_900, 7_500, True),    # beats a weak champion and passes the floor
        (7_200, 9_000, False),   # much better than the champion, still fails the floor
        (float("nan"), 6_000, False),
        (-1.0, 6_000, False),
    ],
)
def test_should_promote(candidate_mae, champion_mae, promote):
    decision = should_promote(candidate_mae, champion_mae, GATES)
    assert decision.act is promote
    assert decision.reason


def test_rejection_reason_names_the_failed_gate():
    assert "floor" in should_promote(7_500, 8_000, GATES).reason
    assert "improvement" in should_promote(5_990, 6_000, GATES).reason


@pytest.mark.parametrize(
    "champion, dataset, champion_mae, force, retrain, why",
    [
        (None, "data-v1", None, False, True, "no champion"),
        (Champion("2", None, None, comparable=False), "data-v1", None, False, True, "predates"),
        (CHAMPION, "data-v2", 6_030, False, True, "new validated dataset"),
        (CHAMPION, "data-v1", 6_100, False, False, "no retraining"),
        (CHAMPION, "data-v1", 6_100, True, True, "forced"),
        (CHAMPION, "data-v1", 6_400, False, True, "degraded"),       # > 5% worse
        (CHAMPION, "data-v1", 7_200, False, True, "above the floor"),
    ],
)
def test_should_retrain(champion, dataset, champion_mae, force, retrain, why):
    decision = should_retrain(champion, dataset, champion_mae, force, GATES)
    assert decision.act is retrain
    assert why in decision.reason
