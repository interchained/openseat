import asyncio

import pytest

from meet_transport import MeetBrowserTransport, UncertainStateError
from transport import Participant, SessionConfig

CFG = SessionConfig(meeting_url="https://meet.google.com/abc-def-ghi",
                    display_name="Consultantly", intro_line="hi")
ROSTER = [Participant(id="p1", name="Alex")]
GOOD_AUDIO = {"input_ok": True, "output_ok": True, "uncertain": False, "reason": ""}


def good_transport(**overrides):
    fakes = dict(joiner=lambda cfg: None,
                 admission_check=lambda: True,
                 roster_fn=lambda: list(ROSTER),
                 audio_check=lambda: dict(GOOD_AUDIO),
                 leaver=lambda: None,
                 chat_sender=lambda text: None,
                 audio_source=lambda: [b"a", b"b"],
                 audio_sink=lambda chunk: None)
    fakes.update(overrides)
    return MeetBrowserTransport(**fakes)


def test_join_with_certain_state():
    t = good_transport()
    asyncio.run(t.join(CFG))
    assert t.joined
    assert asyncio.run(t.participants())[0].name == "Alex"


def test_join_refuses_unadmitted():
    t = good_transport(admission_check=lambda: False)
    with pytest.raises(UncertainStateError) as exc:
        asyncio.run(t.join(CFG))
    assert "admission" in exc.value.reason
    assert t.stopped_reason and not t.joined


def test_join_refuses_uncertain_roster():
    t = good_transport(roster_fn=lambda: None)
    with pytest.raises(UncertainStateError) as exc:
        asyncio.run(t.join(CFG))
    assert "roster" in exc.value.reason


def test_join_refuses_uncertain_or_one_way_audio():
    t = good_transport(audio_check=lambda: {"input_ok": True, "output_ok": False,
                                            "uncertain": False, "reason": ""})
    with pytest.raises(UncertainStateError) as exc:
        asyncio.run(t.join(CFG))
    assert "audio" in exc.value.reason


def test_stub_without_fakes_refuses_to_join():
    t = MeetBrowserTransport()  # nothing injected: must not fake a call
    with pytest.raises(UncertainStateError):
        asyncio.run(t.join(CFG))
    assert not t.joined and t.stopped_reason


def test_audio_and_chat_roundtrip():
    t = good_transport()
    asyncio.run(t.join(CFG))

    async def collect():
        return [c async for c in t.audio_in()]

    assert asyncio.run(collect()) == [b"a", b"b"]

    async def send():
        async def gen():
            yield b"x"
        await t.send_audio(gen())
        await t.send_chat("hello")

    asyncio.run(send())
    assert t.sent_audio == [b"x"] and t.sent_chat == ["hello"]
    asyncio.run(t.leave())
    assert not t.joined
