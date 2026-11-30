import pytest

from openseat.latency import (
    P95_CEILING_MS,
    STAGE_BUDGETS_MS,
    TARGET_TOTAL_MS,
    LatencyTracker,
    percentile,
)

GOOD = {"end_of_turn": 200, "stt_finalization": 100, "brain_first_phrase": 300,
        "tts_first_audio": 150, "playback_transport": 100}  # total 850


def test_budget_table_matches_spec():
    assert sum(STAGE_BUDGETS_MS.values()) == TARGET_TOTAL_MS == 1150
    assert P95_CEILING_MS == 1800


def test_percentile_nearest_rank():
    assert percentile([], 95) == 0.0
    assert percentile([10, 20, 30], 50) == 20
    assert percentile(list(range(1, 101)), 95) == 95


def test_good_turn_has_no_violations():
    t = LatencyTracker()
    total = t.record_turn(GOOD)
    assert total == 850
    assert t.violations() == []
    assert t.report()["within_budget"] is True


def test_stage_and_turn_violations():
    t = LatencyTracker()
    t.record_turn({**GOOD, "brain_first_phrase": 900})  # stage + turn over
    kinds = {(v["kind"], v["stage"]) for v in t.violations()}
    assert ("stage_budget", "brain_first_phrase") in kinds
    assert ("turn_target", None) in kinds


def test_p95_ceiling_violation():
    t = LatencyTracker()
    for _ in range(20):
        t.record_turn({**GOOD, "end_of_turn": 1200})  # total 1850 each
    kinds = {v["kind"] for v in t.violations()}
    assert "p95_ceiling" in kinds
    assert t.report()["total_ms"]["p95"] == 1850


def test_unknown_stage_rejected():
    t = LatencyTracker()
    with pytest.raises(ValueError):
        t.record("magic", 10)
    with pytest.raises(ValueError):
        t.record_turn({"magic": 10})


def test_latency_tick_emitted():
    events = []
    t = LatencyTracker(publish=lambda typ, data: events.append((typ, data)))
    t.record_turn(GOOD)
    assert events and events[0][0] == "latency.tick"
    assert events[0][1]["total_ms"] == 850
