# SPDX-License-Identifier: GPL-3.0-or-later
"""Session core (SPEC §1, §2, §5).

A session is bound at creation to one approved meeting and one approved
recipient list — the mail thread, the call roster, and the summary
recipients are three different lists and are never assumed equal (§5).

State machine: created -> admitted -> consent_pending -> live -> paused
-> ended (paused may return to live; ended is terminal).

Processing is BLOCKED until affirmative consent is recorded for every
present participant (§1). A late arrival or a consent withdrawal pauses
processing until consent is re-established. The kill switch is a
threading.Event owned by the session: setting it cuts capture and
playback immediately and never passes through any model call (§5).
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from .audit import AuditLog

DISCLOSURE_VERSION = "openseat-disclosure-v1"
DISCLOSURE_TEXT = (
    "I am an AI participant. This call's audio is transcribed and "
    "retained as a session record; a summary is prepared for the "
    "approved recipients. Say 'stop' or ask the host to remove me at "
    "any time to end processing."
)

STATES = ("created", "admitted", "consent_pending", "live", "paused", "ended")

_TRANSITIONS = {
    "created": {"admitted", "ended"},
    "admitted": {"consent_pending", "ended"},
    "consent_pending": {"live", "paused", "ended"},
    "live": {"paused", "ended"},
    "paused": {"live", "consent_pending", "ended"},
    "ended": set(),
}


class InvalidTransition(RuntimeError):
    pass


class ProcessingBlocked(RuntimeError):
    """Raised when audio/transcript processing is attempted without
    the consent gate fully satisfied (SPEC §1)."""


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ParticipantConsent:
    participant_id: str
    name: str = ""
    present: bool = True
    consented: bool = False
    consented_at: str | None = None
    withdrawn_at: str | None = None


@dataclass
class Session:
    approved_meeting: str
    approved_recipients: list[str]
    meeting_url: str = ""
    disclosure_version: str = DISCLOSURE_VERSION
    disclosure_text: str = DISCLOSURE_TEXT
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    state: str = "created"
    participants: dict[str, ParticipantConsent] = field(default_factory=dict)
    capture_active: bool = False
    playback_active: bool = False
    pause_reason: str = ""
    end_reason: str = ""
    audit: AuditLog | None = None
    publish: Callable[[str, dict], None] | None = None
    # Kill switch: an Event, not a model call. Anything holding this
    # session can check it; setting it is O(1) and never blocks.
    _kill: threading.Event = field(default_factory=threading.Event, repr=False)

    def __post_init__(self):
        if not self.approved_recipients:
            raise ValueError("a session must be bound to an approved recipient list")
        if self.meeting_url and self.approved_meeting and self.meeting_url != self.approved_meeting:
            raise ValueError("meeting_url does not match the approved meeting")
        if self.audit is not None:
            self.audit.append("session.created", {
                "approved_meeting": self.approved_meeting,
                "approved_recipients": list(self.approved_recipients),
                "disclosure_version": self.disclosure_version,
            })

    # -- internals -----------------------------------------------------
    def _transition(self, to_state: str, reason: str = "") -> None:
        if to_state not in _TRANSITIONS[self.state]:
            raise InvalidTransition(f"{self.state} -> {to_state} is not allowed")
        old, self.state = self.state, to_state
        if self.audit is not None:
            self.audit.state_change(old, to_state, reason)
        if self.publish is not None:
            self.publish("session.state", {"state": to_state, "reason": reason})

    def _set_capture(self, active: bool, reason: str = "") -> None:
        if self.capture_active == active:
            return
        self.capture_active = active
        if self.audit is not None:
            self.audit.capture(active, reason)

    # -- lifecycle -----------------------------------------------------
    def admit(self, participants: list[dict]) -> None:
        """Host admitted the bot; register who is present (§2)."""
        for p in participants:
            pid = p["id"]
            self.participants[pid] = ParticipantConsent(
                participant_id=pid, name=p.get("name", ""), present=True)
        self._transition("admitted", "host admitted the bot")

    def begin_consent(self) -> str:
        """Announce the disclosure and open the consent gate (§1)."""
        if self.audit is not None:
            self.audit.disclosure(self.disclosure_version, self.disclosure_text)
        self._transition("consent_pending", "disclosure announced")
        return self.disclosure_text

    def record_consent(self, participant_id: str, consented: bool = True) -> None:
        if participant_id not in self.participants:
            raise KeyError(f"unknown participant: {participant_id}")
        entry = self.participants[participant_id]
        entry.consented = consented
        entry.consented_at = _utcnow() if consented else None
        entry.withdrawn_at = None if consented else _utcnow()
        if self.audit is not None:
            self.audit.consent(participant_id, consented)
        if self.publish is not None:
            self.publish("consent.changed", {
                "participant_id": participant_id, "consented": consented})
        if not consented and self.state == "live":
            self.pause("consent withdrawn")
        elif consented and self.state == "consent_pending" and self.all_consented():
            self._go_live("consent complete")

    def _go_live(self, reason: str) -> None:
        if self.state == "paused":
            self._transition("live", reason)
        elif self.state == "consent_pending":
            self._transition("live", reason)
        else:
            raise InvalidTransition(f"cannot go live from {self.state}")
        self._set_capture(True, reason)

    def all_consented(self) -> bool:
        present = [p for p in self.participants.values() if p.present]
        return bool(present) and all(p.consented for p in present)

    @property
    def processing_allowed(self) -> bool:
        return (
            self.state == "live"
            and self.capture_active
            and self.all_consented()
            and not self.is_killed
        )

    def require_processing(self) -> None:
        if not self.processing_allowed:
            raise ProcessingBlocked(
                f"processing blocked: state={self.state} "
                f"capture_active={self.capture_active} "
                f"all_consented={self.all_consented()} killed={self.is_killed}"
            )

    def add_participant(self, participant: dict) -> None:
        """Late arrival: pause until the newcomer consents (§1)."""
        pid = participant["id"]
        self.participants[pid] = ParticipantConsent(
            participant_id=pid, name=participant.get("name", ""), present=True)
        if self.state == "live":
            self.pause("late arrival: consent pending")

    def remove_participant(self, participant_id: str) -> None:
        if participant_id in self.participants:
            self.participants[participant_id].present = False

    def pause(self, reason: str = "") -> None:
        if self.state not in ("live", "consent_pending"):
            raise InvalidTransition(f"cannot pause from {self.state}")
        self.pause_reason = reason
        self._set_capture(False, reason or "paused")
        if self.state != "paused":
            self._transition("paused", reason)

    def resume(self) -> bool:
        """Return to live only if the consent gate is satisfied again."""
        if self.state != "paused":
            raise InvalidTransition(f"cannot resume from {self.state}")
        if not self.all_consented():
            return False
        self.pause_reason = ""
        self._go_live("resumed with consent re-established")
        return True

    def leave(self, reason: str = "operator ended the session") -> None:
        if self.state == "ended":
            return
        self._set_capture(False, reason)
        self.playback_active = False
        self.end_reason = reason
        self._transition("ended", reason)

    # -- kill switch (§5: outside the model, immediate) ----------------
    @property
    def is_killed(self) -> bool:
        return self._kill.is_set()

    def kill(self, reason: str = "kill switch") -> None:
        """Cut capture and playback NOW. Synchronous, O(1), and safe to
        call while a brain/STT/TTS call is hanging in another thread:
        nothing here waits on any model."""
        self._kill.set()
        self.playback_active = False
        self._set_capture(False, reason)
        if self.audit is not None:
            self.audit.append("session.killed", {"reason": reason})
        if self.publish is not None:
            self.publish("speech.stopped", {"reason": reason})
            self.publish("session.state", {"state": "ended", "reason": reason})
        if self.state != "ended":
            old, self.state = self.state, "ended"
            self.end_reason = reason
            if self.audit is not None:
                self.audit.state_change(old, "ended", reason)

    # -- speech / summary guards ---------------------------------------
    def begin_playback(self) -> None:
        self.require_processing()
        self.playback_active = True

    def stop_playback(self, reason: str = "barge-in") -> None:
        """Barge-in stop (§3): cut playback; callers drop queued speech."""
        self.playback_active = False
        if self.publish is not None:
            self.publish("speech.stopped", {"reason": reason})

    def assert_recipients_allowed(self, recipients: list[str]) -> None:
        """Summary may go only to the approved recipient list (§5)."""
        extra = [r for r in recipients if r not in self.approved_recipients]
        if extra:
            raise ValueError(f"recipients not on the approved list: {extra}")

    def snapshot(self) -> dict:
        return {
            "session_id": self.session_id,
            "state": self.state,
            "approved_meeting": self.approved_meeting,
            "approved_recipients": list(self.approved_recipients),
            "disclosure_version": self.disclosure_version,
            "capture_active": self.capture_active,
            "playback_active": self.playback_active,
            "processing_allowed": self.processing_allowed,
            "killed": self.is_killed,
            "pause_reason": self.pause_reason,
            "end_reason": self.end_reason,
            "participants": {
                pid: {"name": p.name, "present": p.present,
                      "consented": p.consented, "consented_at": p.consented_at}
                for pid, p in self.participants.items()
            },
        }
