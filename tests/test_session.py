import pytest

from openseat.session import (
    InvalidTransition,
    ProcessingBlocked,
    Session,
)

PEOPLE = [{"id": "p1", "name": "Alex"}, {"id": "p2", "name": "Priya"}]


def make_session(**kw):
    return Session(approved_meeting="https://meet.google.com/abc-def-ghi",
                   meeting_url="https://meet.google.com/abc-def-ghi",
                   approved_recipients=["alex@example.com"], **kw)


def live_session():
    s = make_session()
    s.admit(PEOPLE)
    s.begin_consent()
    s.record_consent("p1")
    s.record_consent("p2")
    return s


def test_bound_to_approved_meeting_and_recipients():
    with pytest.raises(ValueError):
        Session(approved_meeting="m1", approved_recipients=[])
    with pytest.raises(ValueError):
        Session(approved_meeting="m1", meeting_url="other",
                approved_recipients=["a@example.com"])


def test_state_machine_happy_path():
    s = make_session()
    assert s.state == "created"
    s.admit(PEOPLE)
    assert s.state == "admitted"
    s.begin_consent()
    assert s.state == "consent_pending"
    s.record_consent("p1")
    assert s.state == "consent_pending"  # gate not yet satisfied
    s.record_consent("p2")
    assert s.state == "live" and s.capture_active


def test_invalid_transition_rejected():
    s = make_session()
    with pytest.raises(InvalidTransition):
        s.begin_consent()
    with pytest.raises(InvalidTransition):
        s.pause()


def test_processing_blocked_until_everyone_consents():
    s = make_session()
    s.admit(PEOPLE)
    s.begin_consent()
    with pytest.raises(ProcessingBlocked):
        s.require_processing()
    s.record_consent("p1")
    with pytest.raises(ProcessingBlocked):
        s.require_processing()
    s.record_consent("p2")
    s.require_processing()  # must not raise
    assert s.processing_allowed


def test_late_arrival_pauses_until_consent():
    s = live_session()
    s.add_participant({"id": "p3", "name": "Late"})
    assert s.state == "paused" and not s.processing_allowed
    assert s.resume() is False
    s.record_consent("p3")
    assert s.resume() is True and s.state == "live"


def test_consent_withdrawal_pauses():
    s = live_session()
    s.record_consent("p2", consented=False)
    assert s.state == "paused" and not s.capture_active
    with pytest.raises(ProcessingBlocked):
        s.require_processing()


def test_summary_recipients_must_be_approved():
    s = live_session()
    s.assert_recipients_allowed(["alex@example.com"])
    with pytest.raises(ValueError):
        s.assert_recipients_allowed(["stranger@example.com"])


def test_leave_ends_session():
    s = live_session()
    s.leave()
    assert s.state == "ended" and not s.capture_active
