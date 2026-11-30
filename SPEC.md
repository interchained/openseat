# OpenSeat V0 Spec — LOCKED

Locked 2026-11-30 by Mark, incorporating the Oracle's review verdict
(APPROVE WITH CHANGES, 2026-11-30, in reply to Muse's spec email from
interchained@muse.ai). Where this spec and earlier drafts disagree,
this spec wins.

## V0 scope

- **Google Meet only**, browser participant, **controlled and
  host-assisted**: a human operator hosts and admits the bot. No
  unattended client calls until the pilot proves control of capture,
  speech, and delivery.
- Live voice loop in scope for V0: listen, transcribe, answer when
  named, speak, stop when interrupted.
- Zoom, Teams, WhatsApp come after V0 behind the same transport
  interface. WhatsApp = messages and voice notes first; Business
  Calling is a separate 1:1 path later; group calls held until a
  supported path exists.

## Locked requirements (Oracle changes, adopted in full)

### 1. Consent before capture
- On join, the bot announces: it is an AI, what it processes and
  retains, who receives the summary, and how to stop it.
- **Audio is processed only after affirmative consent from everyone
  present.** Pause processing on late arrivals, consent withdrawal,
  or uncertain attendance, until consent is re-established.
- The hash-chained audit log records: disclosure script version,
  per-participant consent with timestamps, and capture start/stop
  events.
- The consent flow is validated by counsel before the first client
  pilot, including Florida § 934.03 prior-consent requirements.

### 2. Admission and audio certainty
- Dedicated browser profile and isolated audio I/O devices for the bot.
- Before processing: verify admission, roster, and two-way audio
  (waiting room, mute state, disconnect, device loss are exercised
  states, not surprises).
- If roster, admission, or media state is uncertain, the bot **stops
  processing and tells the operator why**.

### 3. Latency budget (the voice loop lives or dies here)
| Stage | Budget |
|---|---|
| End-of-turn detection | 300 ms |
| STT finalization | 150 ms |
| Brain → first speakable phrase | 350 ms |
| TTS → first audio | 200 ms |
| Playback / transport | 150 ms |
| **Total target** | **1,150 ms** |
| **p95 ceiling** | **1,800 ms** |

- **Barge-in: playback stops within 200 ms of an interruption, and
  queued speech is cancelled** — never finished "because it was
  already generated."

### 4. Speaker attribution honesty
- Diarization labels stay **separate from verified names**; unknown
  speakers and overlaps are preserved as such, never guessed into a
  name.
- Action items stay **unassigned when attribution is ambiguous**.
- Acceptance testing includes 6 speakers, crosstalk, and background
  speech.

### 5. Summary delivery safety (the month-two failure)
- A session is bound to an **approved meeting and an approved
  recipient list** — mail thread, call roster, and summary recipients
  are three different lists and are never assumed equal.
- **Human review before the first external summaries are sent.**
- The **kill switch lives outside the model**: it cuts capture and
  playback even if inference hangs.

### 6. SSE streaming (Mark, 2026-11-30)
- All live session output streams over **Server-Sent Events (SSE)**:
  transcript segments (partial and final), speaker-attribution updates,
  consent/state changes, latency telemetry, and the bot's outgoing
  speech phrases as they are generated.
- Why SSE: one-way server→client is exactly the shape of a live
  transcript; it rides plain HTTP, reconnects natively
  (`Last-Event-ID`), and lets any client — the operator console, the
  Pages demo, a persona's own dashboard — subscribe with an
  `EventSource` and zero protocol code.
- The brain's reply is streamed phrase-by-phrase into TTS over the
  same event bus, which is how the 350 ms "first speakable phrase"
  budget is met: TTS starts on the first complete phrase, not the
  full reply.
- Commands (speak, mute, leave, kill) travel the other way over the
  session control API — SSE is deliberately not bidirectional; the
  kill switch is a direct control call, never a queued chat message.

## Transport note

Google plans to turn off the Meet Media API on **2027-01-15**; the
browser adapter is therefore an explicit, accepted maintenance
commitment, not an accident. Zoom RTMS is evaluated separately as a
scribing path, not as the V0 transport.

## V0 acceptance test (the Oracle's, verbatim in spirit)

1. Bot is admitted by the host.
2. Bot announces itself; consent is obtained from everyone present
   and logged.
3. Bot listens and transcribes with honest attribution.
4. Bot answers when named, inside the latency budget.
5. Bot stops within 200 ms on interruption or operator command.
6. Bot drafts a summary — held for human review, sent only to the
   approved recipient list.
