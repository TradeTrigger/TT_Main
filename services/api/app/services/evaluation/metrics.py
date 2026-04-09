from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class EvaluationSnapshot:
    theme_hit_rate: float
    leader_hit_rate: float
    ranking_quality: float
    false_positive_rate: float
    gap_fade_rate: float


def composite_score(snapshot: EvaluationSnapshot) -> float:
    return (
        snapshot.theme_hit_rate * 0.3
        + snapshot.leader_hit_rate * 0.25
        + snapshot.ranking_quality * 0.2
        + (1 - snapshot.false_positive_rate) * 0.15
        + (1 - snapshot.gap_fade_rate) * 0.1
    )


def promotable(
    baseline: EvaluationSnapshot,
    candidate_train: EvaluationSnapshot,
    candidate_validation: EvaluationSnapshot,
) -> bool:
    baseline_score = composite_score(baseline)
    train_score = composite_score(candidate_train)
    validation_score = composite_score(candidate_validation)
    return (
        train_score > baseline_score
        and validation_score > baseline_score
        and candidate_validation.false_positive_rate <= baseline.false_positive_rate + 0.02
        and candidate_validation.gap_fade_rate <= baseline.gap_fade_rate + 0.02
    )
