# SPDX-License-Identifier: GPL-3.0-or-later
"""SSE event bus (SPEC §6): every live session output is an event.

Server -> client only, over plain HTTP, native EventSource reconnect
with Last-Event-ID. Commands travel the session control API, not SSE.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import json

EVENT_TYPES = (
    "transcript.partial",   # streaming STT hypothesis
    "transcript.final",     # finalized, diarized segment
    "attribution.update",   # speaker label <-> verified name changes
    "consent.changed",      # consent granted / withdrawn / paused
    "session.state",        # admitted, uncertain-stop, leaving, ended
    "speech.phrase",        # brain phrase as generated (feeds TTS)
    "speech.stopped",       # barge-in / kill: playback cut
    "latency.tick",         # per-stage latency telemetry vs SPEC budget
    "summary.draft",        # draft ready for human review (never auto-sent in V0)
)

@dataclass
class Event:
    type: str
    data: dict
    id: int | None = None

    def __post_init__(self):
        if self.type not in EVENT_TYPES:
            raise ValueError(f"unknown event type: {self.type}")

    def to_sse(self) -> str:
        head = f"id: {self.id}\n" if self.id is not None else ""
        return f"{head}event: {self.type}\ndata: {json.dumps(asdict(self)['data'])}\n\n"
