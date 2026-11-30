# 🪑 OpenSeat

### There's a seat in every call for your AI.

Hey! Welcome. Pull up a chair. 👋

**OpenSeat** is a friendly little harness that lets an AI join your video
calls as a real participant — on **Google Meet, Zoom, Microsoft Teams and
WhatsApp**. It listens, it transcribes, it speaks when it's invited to,
and when the call ends it emails everyone a tidy summary with the action
items. Like a really good colleague who never forgets anything and
doesn't mind taking the notes.

And here's the part we care about most: **it's all yours.** No meeting-bot
cloud in the middle, no per-minute meter running, no stranger's server
holding your conversations. OpenSeat runs on your box — or on
[AiAssistSecure (AiAS)](https://aiassistsecure.com) — with your model,
your voice, your rules. Self-hosted only, from day one. 🏠

---

## ✨ What your AI can do in a call

- 🎧 **Listen** — live transcription, with who's speaking and when
- 🗣️ **Speak** — a real voice in the room, with barge-in (it politely stops
  when a human starts talking)
- 📝 **Take the notes** — decisions, questions and action items, captured
  as they happen
- 👀 **See the screen** — screenshots of shared slides and dashboards
- 💬 **Chat** — links, code and the long words go in the meeting chat
- 📧 **Follow through** — after the call, a summary lands in everyone's
  inbox via its own [AgentMail](https://agentmail.to) mailbox

## 🤫 Friendly by default

Your OpenSeat participant is a good guest:

- It **introduces itself** when it joins — name, who sent it, and that the
  call is being transcribed. No sneaky bots here.
- It's a **silent scribe by default**: muted, taking notes, speaking only
  when you call its name.
- It **leaves when you tell it to**. Every persona has a kill phrase, and
  the human always wins.

## 🔌 Bring your own everything

Nothing is hard-wired. Every piece is a plug, and every plug has a
*local* and an *AiAS* flavour:

| Plug | Local 🏠 | AiAS ☁️ |
|---|---|---|
| **Brain** (the model) | llama.cpp / Imagine on your GPU | AiAS / PIN endpoint |
| **Ears** (speech-to-text) | faster-whisper | AiAS |
| **Voice** (text-to-speech) | Chatterbox / Piper | AiAS |
| **Mailbox** (email) | your own AgentMail inbox | — |
| **Memory** (sessions) | NEDB, on your disk | — |

Swap the brain mid-project, keep your ears local, borrow a cloud voice —
it's your seat, set it up your way.

## 🎭 Meet Consultantly

A **persona** is a name, a voice, a brain, a mailbox and a set of
permissions, all in one small file. Our first persona is
[**Consultantly**](personas/consultantly/) — a consultant who joins client
calls, listens first, answers when named, and follows up by email like a
pro. She's the reference persona; fork her file and make your own.

## 🚀 Quick start

> V0 is in active build: the Google Meet seat works end-to-end first
> (join → transcribe → speak → summary out), and Zoom, Teams and WhatsApp
> follow behind the same interface.

```bash
git clone https://github.com/interchained/openseat
cd openseat
python3 -m venv venv && source venv/bin/activate
pip install pytest && python -m pytest tests/ -q
```

## 📚 Documentation

The full docs live in [`docs/guide/`](docs/guide/README.md) — start
with the locked [V0 spec](SPEC.md), then architecture, consent & the
audit log, SSE streaming, plugs, transports, personas, and the
operator's handbook.

## 📖 The story

Why a seat? Why a consultant? There's a little mythology growing around
this project already — read [**LORE.md**](LORE.md). It's short, and it's
the part we're proudest of.

## ⚖️ Licensing, in plain English

OpenSeat is a multi-license project (full map: [LICENSING.md](LICENSING.md)):

- 🤖 **The bot** (`bot/`) — **BUSL-1.1**. Free to run in your own calls;
  it becomes GPLv3 on 2030-11-30.
- 🧩 **Everything else** (`core/`, `personas/`, docs, tests) — **GPLv3**.
  Share and share alike.
- 🙏 **Vendored AgentCall parts** (`third_party/agentcall/`) — **MIT**,
  theirs, kept exactly as they licensed it.

## 🙏 Thank you, AgentCall

OpenSeat stands on the shoulders of [**AgentCall**](https://agentcall.dev)
by Pattern AI Labs — the original project at
https://github.com/pattern-ai-labs/agentcall (we worked from the fork at
https://github.com/ethgr0wth/agentcall). Their UI templates and stdin
command handling live in `third_party/agentcall/` under their MIT
license, and their hard-won meeting patterns — the call loop, voice
strategies, barge-in handling — inspired our own reimplementation.
OpenSeat does **not** use the AgentCall cloud service; that's the whole
point of building our own seat. But credit where it's due: thank you. 💛

---

Made with 💛 by [Interchained LLC](https://interchained.org) ·
[LORE.md](LORE.md) · [LICENSING.md](LICENSING.md)
