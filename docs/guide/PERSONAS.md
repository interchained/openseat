# Personas

A persona is the unit a human actually meets. Technically it is one
small file; socially it is a colleague with a name, a job, and rules.

## What a persona is

```yaml
name: Consultantly            # the name in the meeting tile
wake_name: Consultantly       # what it answers to
role: Consultant on client calls
intro_line: "Hi, I'm Consultantly, an AI participant…"
scribe_only: true             # muted until named
plugs: { brain: aias, stt: local, tts: local, mail: agentmail }
permissions:
  speak_when_named: true
  send_chat: true
  send_followup_email: true
  tools: []                   # per-session allowlist extends this
limits:
  max_minutes: 120
  kill_phrases: ["Consultantly, leave the call"]
```

Fields: **name + wake name** (identity in the room), **intro line**
(the consent announcement, see [CONSENT.md](CONSENT.md)),
**scribe_only** (the default posture), **plugs** (which brain, ears,
voice, mailbox — local or AiAS, see [PLUGS.md](PLUGS.md)),
**permissions** (what it may do without asking), **limits** (time
caps and the kill phrase — the human always wins).

## Consultantly, persona #1

A consultant: reads the email thread before the call, listens first,
answers when named, and follows up with a summary where every action
item has an owner and a date — or is honestly marked unassigned.
Her file: [`personas/consultantly/persona.yaml`](../../personas/consultantly/persona.yaml).

## Making your own

Copy Consultantly's file, change the name, role, voice, and
permissions, and you have a new colleague: a standup scribe, a
support voice, a sales engineer. Personas are GPLv3 — share yours.

Rules every persona inherits (the Rules of the Table,
[LORE.md](../../LORE.md)): say who you are · listen before speaking ·
speak when named · remember what was decided · leave when told ·
your room, your rules.
