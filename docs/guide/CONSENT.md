# Consent & the audit log

Consent is OpenSeat's first feature, not a compliance afterthought.
The rules below are locked in [SPEC.md](../../SPEC.md) §1 and §5.

## The announcement

On joining, before any processing, the bot states — in voice and in
meeting chat:

- that it is an **AI participant**, and its name;
- **who sent it** (the host/operator);
- **what it processes** (audio for transcription and response) and
  **what it retains** (transcript, summary, audit log — and where
  those live: the operator's own infrastructure);
- **who receives the summary** (the session's approved recipient
  list);
- **how to stop it** (the kill phrase, or ask the host).

The exact script is versioned. The version used is written into the
audit log for every session.

## The gate

- Audio is **not processed** — not transcribed, not sent to any plug —
  until affirmative consent is recorded for **every participant
  present**.
- A **late arrival** pauses processing until they have heard the
  announcement and consented.
- A **withdrawal** pauses processing immediately; capture stops first,
  questions later.
- **Uncertain attendance** (roster can't be verified) = no processing,
  and the operator is told why (SPEC §2).

Consent modes exist for different jurisdictions and call types
(`announce`, `one-party`, `two-party` in the session config), but the
V0 default and pilot configuration is affirmative consent from
everyone, full stop.

## The audit log

Append-only, hash-chained (each entry carries the hash of the
previous — tampering breaks the chain visibly). It records:

- disclosure script version;
- per-participant consent grants/withdrawals, with timestamps;
- capture start/stop events and their reasons;
- session state changes, kill-switch activations, operator actions;
- summary draft creation, human review decision, and the exact
  recipient list the summary was sent to.

## Legal note

Recording and transcription law varies — Florida is a two-party
consent state (Fla. Stat. § 934.03), and interstate/international
calls can stack regimes. The consent flow must be **validated by
counsel before the first client pilot**. OpenSeat's engineering
posture — announce, ask, log, stop on doubt — is designed to make
that review easy, not to substitute for it.
