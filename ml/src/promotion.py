"""Retraining and promotion rules for continuous training.

Primary metric: MAE in USD on the held-out evaluation set (lower is better).
The gates are fixed here, before any evaluation, and logged with every run.
"""

from dataclasses import asdict, dataclass

PRIMARY_METRIC = "mae"
HIGHER_IS_BETTER = False


@dataclass(frozen=True)
class Gates:
    # Quality floor: a model worse than this is never served.
    max_mae: float = 7_000.0
    # A candidate must beat the champion by at least this fraction.
    min_relative_improvement: float = 0.01
    # Retrain when the champion's MAE on the current data has grown by more
    # than this fraction compared with the MAE recorded when it was promoted.
    max_relative_degradation: float = 0.05

    def as_dict(self) -> dict:
        return asdict(self)


GATES = Gates()


@dataclass(frozen=True)
class Champion:
    version: str
    dataset_version: str | None
    recorded_mae: float | None
    # True when trained with the fixed split. A champion from before the split
    # may have seen some evaluation cars, which flatters its score; it is still
    # compared (never replaced unconditionally), so the comparison favours it.
    comparable: bool


@dataclass(frozen=True)
class Decision:
    act: bool
    reason: str


def should_retrain(
    champion: Champion | None,
    dataset_version: str,
    champion_mae: float | None,
    force: bool = False,
    gates: Gates = GATES,
) -> Decision:
    """Decide whether this run trains a candidate."""
    if champion is None:
        return Decision(True, "no champion yet: train a baseline to establish one")
    if not champion.comparable:
        return Decision(
            True,
            f"champion v{champion.version} predates the fixed evaluation split: train a "
            "candidate on the fixed split and compare it with the champion",
        )
    if force:
        return Decision(True, "retraining forced by the operator")
    if champion.dataset_version != dataset_version:
        return Decision(
            True,
            f"new validated dataset version {dataset_version} "
            f"(champion trained on {champion.dataset_version})",
        )
    if champion_mae is not None and champion_mae > gates.max_mae:
        return Decision(
            True, f"champion MAE {champion_mae:.0f} is above the floor {gates.max_mae:.0f}"
        )
    if (
        champion_mae is not None
        and champion.recorded_mae
        and champion_mae > champion.recorded_mae * (1 + gates.max_relative_degradation)
    ):
        return Decision(
            True,
            f"champion MAE degraded from {champion.recorded_mae:.0f} to {champion_mae:.0f}",
        )
    return Decision(
        False,
        f"champion v{champion.version} already trained on {dataset_version} and still "
        f"within its gates (MAE {champion_mae:.0f}): no retraining",
    )


def should_promote(
    candidate_mae: float,
    champion_mae: float | None,
    gates: Gates = GATES,
) -> Decision:
    """Decide whether a trained candidate replaces the champion."""
    if candidate_mae != candidate_mae or candidate_mae < 0:  # NaN or negative
        return Decision(False, f"candidate MAE {candidate_mae} is not a valid score")
    if candidate_mae > gates.max_mae:
        return Decision(
            False,
            f"candidate MAE {candidate_mae:.0f} fails the quality floor {gates.max_mae:.0f}",
        )
    if champion_mae is None:
        return Decision(
            True, f"candidate MAE {candidate_mae:.0f} passes the floor; no comparable champion"
        )
    improvement = (champion_mae - candidate_mae) / champion_mae
    if improvement < gates.min_relative_improvement:
        return Decision(
            False,
            f"candidate MAE {candidate_mae:.0f} vs champion {champion_mae:.0f} "
            f"({improvement:+.2%}) is below the required "
            f"{gates.min_relative_improvement:.0%} improvement",
        )
    return Decision(
        True,
        f"candidate MAE {candidate_mae:.0f} beats champion {champion_mae:.0f} "
        f"by {improvement:.2%}",
    )
