# SPDX-License-Identifier: GPL-3.0-or-later
"""SSE streaming + session control API (SPEC §5, §6).

One stdlib HTTP server, two halves:

* ``GET /sessions/{id}/events`` — Server-Sent Events. Live transcript,
  attribution, consent/state, latency and speech events stream out.
  Resume with the ``Last-Event-ID`` header (or ``?last_event_id=``)
  from an in-memory ring buffer. ``?once=1`` returns the buffered
  backlog and closes (useful for tests and simple pollers).
* ``POST /sessions/{id}/...`` — the control API: join/admit, consent,
  pause, resume, leave, kill. Commands travel here, never over SSE.
  **Kill is a direct synchronous state cut** — it does not call, wait
  on, or queue anything through a model, so it works even while a
  brain call is hanging (§5).
"""
from __future__ import annotations

import json
import threading
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .audit import AuditLog
from .events import Event
from .session import Session

RING_BUFFER_SIZE = 512


class EventHub:
    """Per-session ring buffer + fan-out with Last-Event-ID resume."""

    def __init__(self, maxlen: int = RING_BUFFER_SIZE):
        self._buffers: dict[str, deque[Event]] = {}
        self._next_id: dict[str, int] = {}
        self._cond = threading.Condition()

    def publish(self, session_id: str, type: str, data: dict) -> Event:
        with self._cond:
            next_id = self._next_id.get(session_id, 0) + 1
            self._next_id[session_id] = next_id
            event = Event(type=type, data=data, id=next_id)
            buf = self._buffers.setdefault(session_id, deque(maxlen=RING_BUFFER_SIZE))
            buf.append(event)
            self._cond.notify_all()
            return event

    def events_after(self, session_id: str, last_id: int) -> list[Event]:
        with self._cond:
            return [e for e in self._buffers.get(session_id, ()) if (e.id or 0) > last_id]

    def wait_for_events(self, session_id: str, last_id: int, timeout: float = 15.0) -> list[Event]:
        with self._cond:
            events = self.events_after(session_id, last_id)
            if events:
                return events
            self._cond.wait(timeout=timeout)
            return self.events_after(session_id, last_id)


class SessionRegistry:
    def __init__(self, hub: EventHub, audit_dir: str | Path | None = None):
        self.hub = hub
        self.audit_dir = Path(audit_dir) if audit_dir else None
        self.sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self, approved_meeting: str, approved_recipients: list[str],
               meeting_url: str = "") -> Session:
        audit = None
        session = Session(approved_meeting=approved_meeting,
                          approved_recipients=approved_recipients,
                          meeting_url=meeting_url)
        if self.audit_dir is not None:
            audit = AuditLog(self.audit_dir / f"{session.session_id}.jsonl",
                             session.session_id)
            session.audit = audit
        sid = session.session_id
        session.publish = lambda t, d, _sid=sid: self.hub.publish(_sid, t, d)
        with self._lock:
            self.sessions[sid] = session
        return session

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            return self.sessions.get(session_id)


def make_handler(registry: SessionRegistry):
    hub = registry.hub

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # keep test output clean
            pass

        # -- helpers ---------------------------------------------------
        def _json(self, code: int, obj: dict) -> None:
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            try:
                return json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return {}

        def _parts(self) -> list[str]:
            return [p for p in urlparse(self.path).path.split("/") if p]

        # -- GET -------------------------------------------------------
        def do_GET(self):
            parts = self._parts()
            if len(parts) == 2 and parts[0] == "sessions":
                session = registry.get(parts[1])
                if session is None:
                    return self._json(404, {"error": "unknown session"})
                return self._json(200, session.snapshot())
            if len(parts) == 3 and parts[0] == "sessions" and parts[2] == "events":
                return self._events(parts[1])
            return self._json(404, {"error": "not found"})

        def _events(self, session_id: str):
            if registry.get(session_id) is None:
                return self._json(404, {"error": "unknown session"})
            query = parse_qs(urlparse(self.path).query)
            last_id = int(self.headers.get("Last-Event-ID")
                          or query.get("last_event_id", ["0"])[0] or 0)
            once = query.get("once", ["0"])[0] in ("1", "true")
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            if once:
                # One-shot backlog read: close so clients see EOF.
                self.send_header("Connection", "close")
                self.close_connection = True
            else:
                self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                while True:
                    events = hub.wait_for_events(session_id, last_id,
                                                 timeout=0.2 if once else 15.0)
                    for event in events:
                        self.wfile.write(event.to_sse().encode())
                        last_id = event.id or last_id
                    self.wfile.flush()
                    if once:
                        return
                    if not events:
                        self.wfile.write(b": heartbeat\n\n")
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                return

        # -- POST ------------------------------------------------------
        def do_POST(self):
            parts = self._parts()
            body = self._body()
            if parts == ["sessions"]:
                try:
                    session = registry.create(
                        approved_meeting=body["approved_meeting"],
                        approved_recipients=body["approved_recipients"],
                        meeting_url=body.get("meeting_url", ""))
                except (KeyError, ValueError) as exc:
                    return self._json(400, {"error": str(exc)})
                return self._json(201, session.snapshot())
            if len(parts) == 3 and parts[0] == "sessions":
                session = registry.get(parts[1])
                if session is None:
                    return self._json(404, {"error": "unknown session"})
                action = parts[2]
                try:
                    if action in ("join", "admit"):
                        session.admit(body.get("participants", []))
                        session.begin_consent()
                    elif action == "consent":
                        session.record_consent(body["participant_id"],
                                               bool(body.get("consented", True)))
                    elif action == "pause":
                        session.pause(body.get("reason", "operator pause"))
                    elif action == "resume":
                        if not session.resume():
                            return self._json(409, {
                                "error": "consent gate not satisfied",
                                **session.snapshot()})
                    elif action == "leave":
                        session.leave(body.get("reason", "operator ended the session"))
                    elif action == "kill":
                        # §5: immediate, synchronous, no model in the loop.
                        session.kill(body.get("reason", "kill switch"))
                    else:
                        return self._json(404, {"error": f"unknown action: {action}"})
                except (KeyError, ValueError, RuntimeError) as exc:
                    return self._json(409, {"error": str(exc)})
                return self._json(200, session.snapshot())
            return self._json(404, {"error": "not found"})

    return Handler


def serve(host: str = "127.0.0.1", port: int = 0,
          audit_dir: str | Path | None = None) -> tuple[ThreadingHTTPServer, SessionRegistry]:
    """Create (but do not start) the server; caller runs serve_forever."""
    hub = EventHub()
    registry = SessionRegistry(hub, audit_dir=audit_dir)
    server = ThreadingHTTPServer((host, port), make_handler(registry))
    server.daemon_threads = True
    return server, registry
