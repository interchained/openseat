# Operations

Running OpenSeat in the real world: the operator's handbook.

## Roles

- **Host/operator** — a human. Creates the session, admits the bot,
  owns consent in the room, reviews the first summaries, holds the
  kill switch. V0 is *host-assisted by design* (SPEC).
- **Persona** — the AI participant. Acts only inside its permissions.
- **Participants** — the humans on the call. They consent, or the
  call is not processed. That is not a setting.

## Session checklist

**Before:** create session → bind approved meeting + approved
recipient list → pick persona → verify bot profile + audio devices →
join → host admits → announcement plays → consent collected →
capture starts.

**During:** watch the SSE console for `session.state` (uncertain-stop
means the bot already stopped and said why), `latency.tick` budget
flags, and `consent.changed` (a late arrival pauses processing until
they consent).

**After:** call ends → `summary.draft` → **human reviews** → send
from the persona's AgentMail inbox to the approved list only →
audit log entry closes the session.

## The kill switch

Three ways, all outside the model: the persona's **kill phrase**
spoken in the room, the operator console's kill control, and the
control API's kill call. All three cut capture and playback
immediately and write to the audit log. Test the kill in every pilot
call, on purpose, before you need it.

## Failure behaviour

| Failure | Behaviour |
|---|---|
| Roster/admission uncertain | Stop processing, tell operator why |
| Consent withdrawn | Capture stops immediately, session pauses |
| Brain hangs | Capture + scribe continue; kill still works; speech pauses |
| STT/TTS plug dies | Session state event + operator alert; no silent fake transcript |
| Network drop (console) | SSE auto-reconnects with Last-Event-ID; nothing lost |
| Latency over p95 ceiling | `latency.tick` flags it live; summary notes degraded call quality |

## Development

```bash
git clone https://github.com/interchained/openseat
cd openseat
python3 -m venv venv && source venv/bin/activate
pip install pytest
python -m pytest tests/ -q
```

Licensing per directory is in [LICENSING.md](../../LICENSING.md):
BUSL-1.1 for `bot/`, GPLv3 for the rest, MIT for
`third_party/agentcall/`. Contributions follow the same split —
code you add to `bot/` is BUSL, elsewhere GPLv3.
