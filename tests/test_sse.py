import http.client
import json
import threading
import time
import urllib.request

import pytest

from openseat.events import Event
from openseat.sse import EventHub, serve


def test_event_sse_framing():
    raw = Event(type="transcript.final", data={"text": "hi"}, id=3).to_sse()
    assert raw.startswith("id: 3\nevent: transcript.final\ndata: ")
    assert raw.endswith("\n\n")


def test_hub_assigns_ids_and_resumes():
    hub = EventHub()
    hub.publish("s1", "transcript.partial", {"text": "a"})
    hub.publish("s1", "transcript.final", {"text": "a"})
    assert [e.id for e in hub.events_after("s1", 0)] == [1, 2]
    resumed = hub.events_after("s1", 1)  # Last-Event-ID: 1
    assert len(resumed) == 1 and resumed[0].type == "transcript.final"


@pytest.fixture()
def server(tmp_path):
    srv, registry = serve(port=0, audit_dir=tmp_path)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv, registry, srv.server_address[1]
    srv.shutdown()
    srv.server_close()


def call(port, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request(method, path, json.dumps(body) if body is not None else None,
                 {"Content-Type": "application/json"})
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, json.loads(data or b"{}")


def make_live_session(port):
    status, snap = call(port, "POST", "/sessions", {
        "approved_meeting": "https://meet.google.com/abc-def-ghi",
        "meeting_url": "https://meet.google.com/abc-def-ghi",
        "approved_recipients": ["alex@example.com"]})
    assert status == 201
    sid = snap["session_id"]
    call(port, "POST", f"/sessions/{sid}/join",
         {"participants": [{"id": "p1", "name": "Alex"}]})
    call(port, "POST", f"/sessions/{sid}/consent", {"participant_id": "p1"})
    return sid


def test_control_api_flow(server):
    _, _, port = server
    sid = make_live_session(port)
    status, snap = call(port, "GET", f"/sessions/{sid}")
    assert status == 200 and snap["state"] == "live"
    assert snap["processing_allowed"] is True
    status, snap = call(port, "POST", f"/sessions/{sid}/pause", {"reason": "operator"})
    assert snap["state"] == "paused"
    status, snap = call(port, "POST", f"/sessions/{sid}/resume", {})
    assert snap["state"] == "live"
    status, snap = call(port, "POST", f"/sessions/{sid}/leave", {})
    assert snap["state"] == "ended"


def test_sse_endpoint_streams_and_resumes(server):
    _, registry, port = server
    sid = make_live_session(port)
    registry.hub.publish(sid, "transcript.final", {"text": "hello room"})
    url = f"http://127.0.0.1:{port}/sessions/{sid}/events?once=1"
    with urllib.request.urlopen(url, timeout=5) as resp:
        assert resp.headers["Content-Type"] == "text/event-stream"
        body = resp.read().decode()
    assert "event: session.state" in body
    assert "event: transcript.final" in body
    assert "hello room" in body
    # Resume from the transcript event's id: only later events arrive.
    lines = [ln for ln in body.splitlines() if ln.startswith("id: ")]
    last_id = int(lines[-1].split(": ")[1])
    registry.hub.publish(sid, "transcript.final", {"text": "after resume"})
    req = urllib.request.Request(url, headers={"Last-Event-ID": str(last_id)})
    with urllib.request.urlopen(req, timeout=5) as resp:
        resumed = resp.read().decode()
    assert "after resume" in resumed and "hello room" not in resumed


def test_kill_switch_works_while_brain_call_hangs(server):
    _, registry, port = server
    sid = make_live_session(port)
    session = registry.get(sid)
    session.begin_playback()
    hang = threading.Event()
    brain = threading.Thread(target=hang.wait, args=(60,), daemon=True)
    brain.start()  # a brain call that never returns
    started = time.monotonic()
    status, snap = call(port, "POST", f"/sessions/{sid}/kill", {})
    elapsed = time.monotonic() - started
    assert status == 200
    assert elapsed < 2.0  # kill did not wait on the hanging call
    assert snap["killed"] is True
    assert snap["capture_active"] is False and snap["playback_active"] is False
    assert snap["state"] == "ended" and snap["processing_allowed"] is False
    hang.set()
