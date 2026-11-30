# SPDX-License-Identifier: BUSL-1.1
"""Google Meet browser transport — STUB with injectable checks (BUSL-1.1).

V0 surface only. The real browser automation (headless Chromium with a
dedicated profile and isolated audio devices, SPEC §2) plugs in behind
the injectable callables below:

    joiner(cfg)            -> None, performs the browser join
    admission_check()      -> bool, True only when admission is CERTAIN
    roster_fn()            -> list[Participant]
    audio_check()          -> {"input_ok": bool, "output_ok": bool,
                               "uncertain": bool, "reason": str}
    leaver()               -> None
    chat_sender(text)      -> None
    audio_source()         -> iterable of bytes chunks
    audio_sink(chunk)      -> None

With no callables injected, every check reports UNCERTAIN and join
refuses — a stub must never pretend to be in a call (§2: on uncertain
roster/admission/media state, stop and surface the reason).
"""
from __future__ import annotations

from typing import AsyncIterator, Callable

from transport import Participant, SessionConfig


class UncertainStateError(RuntimeError):
    """Roster/admission/media state could not be verified (SPEC §2)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _uncertain(what: str) -> Callable:
    def _check(*args, **kwargs):
        raise UncertainStateError(
            f"{what}: browser automation not implemented (TODO V0) — "
            "state cannot be verified, refusing to proceed")
    return _check


class MeetBrowserTransport:
    """Implements the Transport protocol shape from transport.py."""

    def __init__(
        self,
        joiner: Callable | None = None,
        admission_check: Callable | None = None,
        roster_fn: Callable | None = None,
        audio_check: Callable | None = None,
        leaver: Callable | None = None,
        chat_sender: Callable | None = None,
        audio_source: Callable | None = None,
        audio_sink: Callable | None = None,
    ):
        self._joiner = joiner or _uncertain("join")
        self._admission_check = admission_check or (lambda: False)
        self._roster_fn = roster_fn or (lambda: None)
        self._audio_check = audio_check or (
            lambda: {"input_ok": False, "output_ok": False,
                     "uncertain": True, "reason": "audio check not implemented"})
        self._leaver = leaver or (lambda: None)
        self._chat_sender = chat_sender or (lambda text: None)
        self._audio_source = audio_source or (lambda: [])
        self._audio_sink = audio_sink or (lambda chunk: None)
        self.cfg: SessionConfig | None = None
        self.joined = False
        self.stopped_reason: str = ""
        self.sent_chat: list[str] = []
        self.sent_audio: list[bytes] = []

    # -- certainty gate (SPEC §2) --------------------------------------
    def _verify_certain(self) -> list[Participant]:
        if not self._admission_check():
            raise UncertainStateError("admission not verified (still in waiting room?)")
        roster = self._roster_fn()
        if roster is None:
            raise UncertainStateError("roster unavailable — attendance is uncertain")
        audio = self._audio_check()
        if audio.get("uncertain"):
            raise UncertainStateError(f"audio state uncertain: {audio.get('reason', '')}")
        if not audio.get("input_ok") or not audio.get("output_ok"):
            raise UncertainStateError(
                f"two-way audio not verified: input_ok={audio.get('input_ok')} "
                f"output_ok={audio.get('output_ok')}")
        return list(roster)

    # -- Transport protocol ---------------------------------------------
    async def join(self, cfg: SessionConfig) -> None:
        self.cfg = cfg
        try:
            self._joiner(cfg)
            self._roster = self._verify_certain()
        except UncertainStateError as exc:
            self.stopped_reason = exc.reason
            self.joined = False
            raise
        self.joined = True

    async def leave(self) -> None:
        self._leaver()
        self.joined = False

    async def audio_in(self) -> AsyncIterator[bytes]:
        if not self.joined:
            raise UncertainStateError("audio_in requested while not joined")
        for chunk in self._audio_source():
            yield chunk

    async def send_audio(self, chunks: AsyncIterator[bytes]) -> None:
        async for chunk in chunks:
            if self.stopped_reason:
                return  # stopped: drop queued speech, never finish it (§3)
            self.sent_audio.append(chunk)
            self._audio_sink(chunk)

    async def send_chat(self, text: str) -> None:
        self.sent_chat.append(text)
        self._chat_sender(text)

    async def participants(self) -> list[Participant]:
        if not self.joined:
            return []
        return self._verify_certain()

    async def screenshot(self) -> bytes | None:
        # TODO V0: capture the shared-screen tile from the browser page.
        return None
