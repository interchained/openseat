# SPDX-License-Identifier: BUSL-1.1
"""OpenSeat Bot — transport interface (BUSL-1.1, see LICENSE-BUSL).

One participant interface for every platform. The brain, STT and TTS
plugs never know which transport they are riding on. Self-hosted only:
no third-party meeting cloud is used or required.

Implementations land in order: MeetBrowserTransport (V0), then Zoom,
Teams, WhatsApp.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import AsyncIterator, Protocol


@dataclass
class Participant:
    id: str
    name: str
    speaking: bool = False


@dataclass
class TranscriptSegment:
    speaker: str
    text: str
    start_ms: int
    end_ms: int
    final: bool = True


@dataclass
class SessionConfig:
    meeting_url: str
    display_name: str                 # the name the room sees
    intro_line: str                    # consent/disclosure spoken + posted in chat on join
    consent_mode: str = "announce"     # announce | one-party | two-party
    scribe_only: bool = True           # muted, notes only, speaks when named
    wake_name: str = "Consultantly"
    max_minutes: int = 120


class Transport(Protocol):
    async def join(self, cfg: SessionConfig) -> None: ...
    async def leave(self) -> None: ...
    async def audio_in(self) -> AsyncIterator[bytes]: ...
    async def send_audio(self, chunks: AsyncIterator[bytes]) -> None: ...
    async def send_chat(self, text: str) -> None: ...
    async def participants(self) -> list[Participant]: ...
    async def screenshot(self) -> bytes | None: ...
