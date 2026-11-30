# SPDX-License-Identifier: GPL-3.0-or-later
"""Latency tracker for the voice loop (SPEC §3).

Records per-stage milliseconds against the locked budget table and
reports violations: a stage over its own budget, a turn over the
1,150 ms target, or the p95 of turns over the 1,800 ms ceiling.
Optionally emits a ``latency.tick`` event per recorded turn (SPEC §6).
"""
from __future__ import annotations

import math
from typing import Callable

STAGE_BUDGETS_MS = {
    "end_of_turn": 300,
    "stt_finalization": 150,
    "brain_first_phrase": 350,
    "tts_first_audio": 200,
    "playback_transport": 150,
}
TARGET_TOTAL_MS = 1150
P95_CEILING_MS = 1800
BARGE_IN_BUDGET_MS = 200


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile; 0.0 for an empty sample."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100.0 * len(ordered)))
    return float(ordered[rank - 1])


class LatencyTracker:
    def __init__(self, publish: Callable[[str, dict], None] | None = None):
        self._publish = publish
        self._stages: dict[str, list[float]] = {s: [] for s in STAGE_BUDGETS_MS}
        self._totals: list[float] = []

    def record(self, stage: str, ms: float) -> None:
        if stage not in STAGE_BUDGETS_MS:
            raise ValueError(f"unknown latency stage: {stage}")
        self._stages[stage].append(float(ms))

    def record_turn(self, stages_ms: dict[str, float], emit: bool = True) -> float:
        """Record one full voice-loop turn; returns its total ms."""
        unknown = set(stages_ms) - set(STAGE_BUDGETS_MS)
        if unknown:
            raise ValueError(f"unknown latency stage(s): {sorted(unknown)}")
        for stage, ms in stages_ms.items():
            self.record(stage, ms)
        total = float(sum(stages_ms.values()))
        self._totals.append(total)
        if emit and self._publish is not None:
            self._publish(
                "latency.tick",
                {"stages_ms": dict(stages_ms), "total_ms": total,
                 "target_ms": TARGET_TOTAL_MS, "p95_ceiling_ms": P95_CEILING_MS},
            )
        return total

    @property
    def totals(self) -> list[float]:
        return list(self._totals)

    def violations(self) -> list[dict]:
        """Every budget violation in the recorded samples."""
        out: list[dict] = []
        for stage, budget in STAGE_BUDGETS_MS.items():
            for ms in self._stages[stage]:
                if ms > budget:
                    out.append({"kind": "stage_budget", "stage": stage,
                                "observed_ms": ms, "budget_ms": budget})
        for total in self._totals:
            if total > TARGET_TOTAL_MS:
                out.append({"kind": "turn_target", "stage": None,
                            "observed_ms": total, "budget_ms": TARGET_TOTAL_MS})
        p95 = percentile(self._totals, 95)
        if self._totals and p95 > P95_CEILING_MS:
            out.append({"kind": "p95_ceiling", "stage": None,
                        "observed_ms": p95, "budget_ms": P95_CEILING_MS})
        return out

    def report(self) -> dict:
        return {
            "turns": len(self._totals),
            "stage_budgets_ms": dict(STAGE_BUDGETS_MS),
            "target_total_ms": TARGET_TOTAL_MS,
            "p95_ceiling_ms": P95_CEILING_MS,
            "total_ms": {
                "mean": (sum(self._totals) / len(self._totals)) if self._totals else 0.0,
                "p95": percentile(self._totals, 95),
                "max": max(self._totals) if self._totals else 0.0,
            },
            "stages": {
                stage: {"mean": (sum(v) / len(v)) if v else 0.0,
                        "p95": percentile(v, 95),
                        "max": max(v) if v else 0.0,
                        "budget_ms": STAGE_BUDGETS_MS[stage]}
                for stage, v in self._stages.items()
            },
            "violations": self.violations(),
            "within_budget": not self.violations(),
        }
