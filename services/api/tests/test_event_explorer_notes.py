from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from app.models.entities import AgentRun
from app.repositories.dashboard import _agent_notes_for_cluster


def _agent_run(role: str, cluster_key: str, *, minutes: int, thesis: str) -> AgentRun:
    return AgentRun(
        prediction_run_id=uuid.uuid4(),
        role=role,
        model="gpt-test",
        input_hash=f"{role}-{cluster_key}-{minutes}",
        output_json={"cluster_key": cluster_key, "thesis": thesis},
        created_at=datetime.now(UTC) + timedelta(minutes=minutes),
    )


def test_agent_notes_are_scoped_and_ordered_by_cluster() -> None:
    runs = [
        _agent_run("sector_analyst", "cluster-a", minutes=2, thesis="섹터 관점 코멘트"),
        _agent_run("macro_analyst", "cluster-b", minutes=1, thesis="다른 클러스터 코멘트"),
        _agent_run("final_judge", "cluster-a", minutes=3, thesis="최종 판단"),
        _agent_run("macro_analyst", "cluster-a", minutes=1, thesis="매크로 관점 코멘트"),
    ]

    notes = _agent_notes_for_cluster(runs, "cluster-a")

    assert notes == [
        {"role": "매크로 분석가", "note": "매크로 관점 코멘트"},
        {"role": "섹터 분석가", "note": "섹터 관점 코멘트"},
        {"role": "최종 판단자", "note": "최종 판단"},
    ]


def test_agent_notes_keep_first_note_per_role() -> None:
    runs = [
        _agent_run("macro_analyst", "cluster-a", minutes=1, thesis="첫 번째 의견"),
        _agent_run("macro_analyst", "cluster-a", minutes=2, thesis="두 번째 의견"),
    ]

    notes = _agent_notes_for_cluster(runs, "cluster-a")

    assert notes == [{"role": "매크로 분석가", "note": "첫 번째 의견"}]
