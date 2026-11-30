# SSE streaming

All live session output streams over **Server-Sent Events**
(SPEC §6). One endpoint, plain HTTP, any client:

```
GET /sessions/{session_id}/events
Accept: text/event-stream
```

```js
const es = new EventSource(`/sessions/${id}/events`);
es.addEventListener('transcript.final', e => renderCaption(JSON.parse(e.data)));
es.addEventListener('speech.stopped', () => markInterrupted());
```

## Why SSE (and not WebSockets)

- The live output of a call is **one-way**: server → client. SSE is
  exactly that shape, with no protocol ceremony.
- **Native reconnect**: `EventSource` retries automatically and sends
  `Last-Event-ID`; the server replays from its ring buffer so a
  dropped console tab loses nothing.
- **Every client is equal**: operator console, a persona dashboard,
  the GitHub Pages demo, a log tail — all just subscribe.
- Commands do **not** ride SSE. Speak/mute/leave/**kill** go through
  the session control API as direct calls. The kill switch is never a
  message in a queue the model might be too busy to read.

## Event types

| Event | Payload (essentials) | Meaning |
|---|---|---|
| `transcript.partial` | speaker label, text, start_ms | streaming STT hypothesis; may be revised |
| `transcript.final` | speaker label, text, start/end_ms | finalized diarized segment |
| `attribution.update` | label, verified name or null | a label was (or was not) matched to a person |
| `consent.changed` | participant, granted/withdrawn, ts | consent gate state moved |
| `session.state` | state, reason | admitted, paused, uncertain-stop, ended… |
| `speech.phrase` | phrase text, index | one speakable phrase from the brain, en route to TTS |
| `speech.stopped` | reason | barge-in or kill cut playback; queue cancelled |
| `latency.tick` | per-stage ms, budget flags | live budget telemetry (SPEC §3) |
| `summary.draft` | draft id | summary ready for **human review** (never auto-sent in V0) |

## The phrase pipeline

The 350 ms "first speakable phrase" budget is met by streaming: the
brain's reply is chunked into phrases as it generates; each phrase is
emitted as `speech.phrase` and handed to TTS immediately. TTS speaks
phrase 1 while the brain is still writing phrase 4. If a human
interrupts, `speech.stopped` fires, playback halts within 200 ms,
and unsent phrases are discarded.
