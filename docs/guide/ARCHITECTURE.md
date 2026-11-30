# Architecture

OpenSeat is four layers, each independently swappable, with the locked
V0 spec ([SPEC.md](../../SPEC.md)) governing how they behave together.

```
┌──────────────────────────────────────────────────────────────┐
│ PERSONAS          Consultantly · (scribes, support, sales…)  │
│                   name + voice + brain + mailbox + perms     │
├──────────────────────────────────────────────────────────────┤
│ SESSION CORE      lifecycle · consent gate · audit log       │
│ (GPLv3)           attribution · latency budget · kill switch │
│                   SSE event bus → every client, live         │
├──────────────────────────────────────────────────────────────┤
│ PLUGS             Brain · STT · TTS · Mail · Store           │
│ (GPLv3)           each: local implementation OR AiAS         │
├──────────────────────────────────────────────────────────────┤
│ BOT / TRANSPORTS  Meet (V0) · Zoom · Teams · WhatsApp        │
│ (BUSL-1.1)        one participant interface for all of them  │
└──────────────────────────────────────────────────────────────┘
```

## Design invariants

1. **The brain never knows the platform.** Transports expose one
   interface (`bot/transport.py`): join, leave, audio in/out, chat,
   participants, screenshot. A persona running on Meet today runs on
   Zoom tomorrow with no code change above the transport line.
2. **Consent gates capture, not the other way round.** The session core
   refuses to process audio until consent is recorded for everyone
   present. There is no code path around the gate.
3. **The kill switch is not a model feature.** It is a control-plane
   call that cuts capture and playback directly. If inference hangs,
   the kill still lands.
4. **Everything live is an SSE event.** Transcripts, attribution,
   consent changes, latency — one event bus, one stream, any number of
   subscribers. See [SSE.md](SSE.md).
5. **Attribution is honest or it is nothing.** Speaker labels from
   diarization are never silently promoted to verified names.
6. **Self-hosted only.** Every layer runs on the operator's
   infrastructure or AiAssistSecure. No third-party meeting cloud is
   required, contacted, or aware the call happened.

## Data flow, one call

1. Operator creates a session bound to an **approved meeting** and an
   **approved recipient list** (SPEC §5).
2. Transport joins; operator (host) admits the bot.
3. Bot announces itself (persona intro line, in voice and chat);
   session enters `consent_pending`.
4. Participants consent (or not). Consent events are written to the
   hash-chained audit log with timestamps and the disclosure version.
   On full consent, capture starts.
5. Audio → VAD → STT → diarized segments → SSE `transcript.*` events.
   The brain consumes the transcript; when the persona is named (or in
   a non-scribe mode, when it decides to speak), its reply streams
   phrase-by-phrase (`speech.phrase`) into TTS and out as audio.
   Barge-in emits `speech.stopped` and cancels the queue.
6. Latency per stage is measured against the SPEC budget and emitted
   as `latency.tick`; violations are visible live, not discovered in
   a post-mortem.
7. Call ends (or kill/leave). The brain drafts a summary +
   action items (`summary.draft`). In V0 a **human reviews it** before
   it is sent, via the persona's AgentMail inbox, to the approved
   recipient list only.
