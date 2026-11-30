# OpenSeat licensing map

OpenSeat is a multi-license project. The license that applies depends on
which part you are using:

| Part | Path | License |
|---|---|---|
| The bot (meeting transports, media pipeline, session runtime) | `bot/` | **BUSL-1.1** — see `bot/LICENSE-BUSL`; converts to GPLv3 on 2030-11-30 |
| Everything else (harness core, provider plugs, AgentMail leg, personas incl. Consultantly, docs, tests) | `core/`, `personas/`, `docs/`, `tests/` | **GPLv3** — see `LICENSE-GPLv3` |
| Vendored AgentCall material | `third_party/agentcall/` | **MIT** — original license preserved in `third_party/agentcall/LICENSE-MIT` |

## Attribution

OpenSeat builds on ideas and selected standalone components from
**AgentCall** by Pattern AI Labs:

- Original project: https://github.com/pattern-ai-labs/agentcall
- AgentCall site: https://agentcall.dev
- Working fork used for this project: https://github.com/ethgr0wth/agentcall

Vendored under MIT in `third_party/agentcall/`: the meeting UI templates
(avatar, orb, ring, pattern, dashboard, blank, voice-agent) and the
stdin command-handling script — the parts that run standalone with no
dependency on the AgentCall cloud service.

Patterns credited to AgentCall and reimplemented in OpenSeat's own code
(not copied): the call-loop shape, the direct / collaborative / realtime
voice strategies, VAD utterance buffering, barge-in handling, and crash
recovery by reconnecting to an active call.

OpenSeat is **self-hosted only**: it does not use, require, or connect to
the AgentCall cloud (`api.agentcall.dev`). All meeting, transcription,
inference, speech and email functions run on infrastructure you control,
locally or on AiAssistSecure (AiAS).
