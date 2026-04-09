from app.services.events.scoring import (
    classify_event,
    directness_score,
    market_confirmation_score,
    novelty_score,
    persistence_score,
)


def test_classify_event_ai_semiconductor() -> None:
    assert classify_event("NVIDIA raises AI chip guidance", "GPU and HBM demand surged") == "ai_semiconductor"


def test_classify_event_does_not_match_substring_inside_other_words() -> None:
    assert (
        classify_event(
            "Agencies request comment to maintain capital strength",
            "The proposal helps maintain resilience in the banking system",
        )
        != "ai_semiconductor"
    )


def test_novelty_score_penalizes_repetition() -> None:
    assert novelty_score(1, 48) > novelty_score(9, 4)


def test_directness_score_rewards_explicit_policy_terms() -> None:
    assert directness_score("Fed rate decision", "Official guidance from the Fed") >= 0.5


def test_persistence_score_prefers_policy_categories() -> None:
    assert persistence_score("monetary_policy", "multi-year shift") > persistence_score("biotech", "single trial")


def test_market_confirmation_score_uses_average_magnitude() -> None:
    assert market_confirmation_score([1.2, -1.0, 0.8]) > 0.35
