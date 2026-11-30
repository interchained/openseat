# Plugs: brain, ears, voice, mailbox, memory

Every external capability is a plug with two flavours — **local** and
**AiAS** — chosen per persona, per session. Interfaces live in
`core/openseat/plugs.py`.

## Brain (inference)

- **Local:** any OpenAI-compatible endpoint on your own hardware —
  llama.cpp serving Imagine, Glimmer, or any GGUF on your GPU box.
- **AiAS:** the AiAssistSecure / PIN endpoint.
- Contract: given the diarized transcript and the persona, produce a
  reply — **streamed phrase-by-phrase** (see [SSE.md](SSE.md)).
- The brain is the *only* plug that can be slow without breaking the
  call, because the session core never blocks capture, consent, or
  the kill switch on a brain call.

## Ears (STT)

- **Local:** faster-whisper on your GPU/CPU.
- **AiAS:** AiAS transcription endpoint.
- Contract: audio chunks in, partial + final segments out, with
  diarization labels (`unknown-1`, `unknown-2`, …). Labels are *not*
  names — see attribution honesty in
  [ARCHITECTURE.md](ARCHITECTURE.md).

## Voice (TTS)

- **Local:** Chatterbox or Piper.
- **AiAS:** AiAS voice endpoint.
- Contract: phrase in, audio out, **and a hard `stop()`** — barge-in
  compliance (≤200 ms) is a plug requirement, not a hope. A TTS that
  cannot stop mid-phrase cannot be a V0 voice plug.

## Mailbox (AgentMail)

- Each persona gets **its own AgentMail inbox** with an
  **inbox-scoped key** — never a copy of the organization key, and
  inboxes are created inside the operator's existing organization
  (re-running agent self-signup rotates the org key and knocks the
  first agent offline — a Persephone lesson, learned once, kept).
- **Before the call:** the persona reads its inbox for the meeting
  thread — agenda, documents, prior decisions.
- **After the call:** the summary + action items are sent **from the
  persona's inbox**, to the session's approved recipient list only,
  after human review (V0).

## Memory (session store)

- **NEDB**, embedded, on the operator's disk: sessions, transcripts,
  summaries, and the hash-chained audit log (see
  [CONSENT.md](CONSENT.md)).
- Nothing about a call leaves the operator's infrastructure unless
  the operator's own plugs send it (e.g. an AiAS brain call carries
  transcript text to AiAS — the operator chose that plug).
