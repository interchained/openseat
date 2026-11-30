# Transports

One participant interface (`bot/transport.py`), one implementation
per platform. The interface: `join`, `leave`, `audio_in`,
`send_audio`, `send_chat`, `participants`, `screenshot`.

## Google Meet — V0

- **Browser participant**: a real Chromium profile joins as a named
  guest/user, is admitted by the human host, and pipes audio through
  isolated virtual devices.
- Dedicated profile, dedicated audio I/O (SPEC §2). Admission,
  roster, and two-way audio are **verified before processing**; on
  uncertainty the transport stops and reports the reason.
- Maintenance note (SPEC): Google retires the Meet Media API on
  **2027-01-15**. The browser adapter is an accepted, ongoing
  maintenance commitment — budget for Meet UI churn.

## Zoom — post-V0

- Evaluated paths: Meeting SDK (embedded participant) and **RTMS**
  (real-time media streams) for a scribing-first mode.
- The Oracle's guidance: evaluate RTMS **separately**, as a scribing
  path — it is not the V0 transport and does not block Meet.

## Microsoft Teams — post-V0

- Browser participant reusing the Meet approach first (same WebRTC
  shape), native/media-bot APIs evaluated after.

## WhatsApp — staged, honestly

WhatsApp is two different problems wearing one name:

1. **Messages and voice notes** — first. Via the WhatsApp Business /
   Cloud API and connected WhatsApp accounts: the persona can be
   briefed by message, send summaries, and exchange voice notes
   (STT/TTS plugs do the rest). This is a *messaging* persona
   surface, and it works with supported APIs.
2. **Calls** — later, and only on supported paths. Business Calling
   (1:1) is a separate evaluation. **Group calls are held** until a
   supported path exists. OpenSeat does not ship hacks that automate
   a personal WhatsApp client against the platform's terms and call
   it a feature.

## Adding a transport

Implement the protocol, pass the same acceptance test as Meet
(SPEC: admit → consent → listen → answer when named → stop →
draft summary), and the rest of OpenSeat — personas, plugs, SSE,
consent, audit — works unchanged. That is the entire point of the
interface.
