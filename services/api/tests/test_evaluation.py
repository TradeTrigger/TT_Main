from app.services.evaluation.metrics import EvaluationSnapshot, promotable


def test_promotable_requires_validation_improvement() -> None:
    baseline = EvaluationSnapshot(0.42, 0.28, 0.36, 0.25, 0.31)
    candidate_train = EvaluationSnapshot(0.48, 0.33, 0.41, 0.23, 0.28)
    candidate_validation = EvaluationSnapshot(0.47, 0.31, 0.4, 0.24, 0.29)
    assert promotable(baseline, candidate_train, candidate_validation) is True


def test_promotable_blocks_false_positive_regression() -> None:
    baseline = EvaluationSnapshot(0.42, 0.28, 0.36, 0.25, 0.31)
    candidate_train = EvaluationSnapshot(0.5, 0.34, 0.41, 0.3, 0.28)
    candidate_validation = EvaluationSnapshot(0.47, 0.31, 0.4, 0.35, 0.29)
    assert promotable(baseline, candidate_train, candidate_validation) is False
