# SPDX-License-Identifier: GPL-3.0-or-later
"""Append-only, hash-chained audit log (SPEC §1, §5).

One JSON object per line. Each record carries the hash of the previous
record, so any edit, deletion, or reordering of history breaks the
chain and is detectable with :func:`verify_file`. Prometheus pattern:
the log is the evidence — disclosure version, per-participant consent
with timestamps, capture start/stop, and every state change land here.
"""
from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

GENESIS_HASH = "0" * 64


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _record_hash(prev_hash: str, body: dict) -> str:
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{prev_hash}:{canonical}".encode("utf-8")).hexdigest()


class AuditLog:
    """Thread-safe append-only writer for one session's audit file."""

    def __init__(self, path: str | Path, session_id: str):
        self.path = Path(path)
        self.session_id = session_id
        self._lock = threading.Lock()
        self._seq = 0
        self._prev_hash = GENESIS_HASH
        if self.path.exists() and self.path.stat().st_size:
            last = self._read_last()
            if last is not None:
                self._seq = int(last["seq"])
                self._prev_hash = last["hash"]

    def _read_last(self) -> dict | None:
        last = None
        with self.path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    last = json.loads(line)
        return last

    def append(self, event_type: str, data: dict | None = None) -> dict:
        """Append one record and return it (including its hash)."""
        with self._lock:
            self._seq += 1
            body = {
                "seq": self._seq,
                "session_id": self.session_id,
                "ts": _utcnow(),
                "type": event_type,
                "data": data or {},
                "prev_hash": self._prev_hash,
            }
            record = dict(body)
            record["hash"] = _record_hash(self._prev_hash, body)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, sort_keys=True) + "\n")
            self._prev_hash = record["hash"]
            return record

    # Named helpers for the events SPEC §1/§5 require by name.
    def disclosure(self, version: str, text: str) -> dict:
        return self.append("disclosure", {"version": version, "text": text})

    def consent(self, participant_id: str, consented: bool, ts: str | None = None) -> dict:
        return self.append(
            "consent",
            {"participant_id": participant_id, "consented": consented, "ts": ts or _utcnow()},
        )

    def capture(self, started: bool, reason: str = "") -> dict:
        return self.append("capture.start" if started else "capture.stop", {"reason": reason})

    def state_change(self, from_state: str, to_state: str, reason: str = "") -> dict:
        return self.append(
            "state.change", {"from": from_state, "to": to_state, "reason": reason}
        )


def read_records(path: str | Path) -> list[dict]:
    records = []
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def verify_records(records: list[dict]) -> bool:
    """True iff the hash chain is intact and sequences are 1..n."""
    prev = GENESIS_HASH
    for i, record in enumerate(records, start=1):
        if record.get("seq") != i or record.get("prev_hash") != prev:
            return False
        body = {k: record[k] for k in ("seq", "session_id", "ts", "type", "data", "prev_hash")}
        if _record_hash(prev, body) != record.get("hash"):
            return False
        prev = record["hash"]
    return True


def verify_file(path: str | Path) -> bool:
    return verify_records(read_records(path))
