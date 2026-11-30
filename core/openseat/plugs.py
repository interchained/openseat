# SPDX-License-Identifier: GPL-3.0-or-later
"""Provider plugs: every external capability is a swappable plug.

Each plug has a `local` and an `aias` implementation path. A persona picks
one per capability; nothing in the harness hard-wires a vendor.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import AsyncIterator, Protocol


class BrainPlug(Protocol):
    """Inference: local OpenAI-compatible endpoint (llama.cpp/Imagine) or AiAS/PIN."""
    async def reply(self, transcript: list[dict], persona: dict) -> str: ...


class STTPlug(Protocol):
    """Speech-to-text: local faster-whisper or AiAS."""
    async def transcribe(self, audio_chunks: AsyncIterator[bytes]) -> AsyncIterator[dict]: ...


class TTSPlug(Protocol):
    """Text-to-speech: local Chatterbox/Piper or AiAS. Must support stop() for barge-in."""
    async def speak(self, text: str) -> AsyncIterator[bytes]: ...
    def stop(self) -> None: ...


class MailPlug(Protocol):
    """AgentMail: one inbox per agent, inbox-scoped key (never the org key)."""
    async def read_context(self, meeting_ref: str) -> list[dict]: ...
    async def send_summary(self, to: list[str], subject: str, body: str) -> str: ...


@dataclass
class PlugSet:
    brain: BrainPlug
    stt: STTPlug
    tts: TTSPlug
    mail: MailPlug | None = None
