import json

from openseat.audit import AuditLog, read_records, verify_file, verify_records
from openseat.session import Session


def test_hash_chain_roundtrip(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path, "sess-1")
    log.disclosure("v1", "I am an AI")
    log.consent("p1", True)
    log.capture(True, "consent complete")
    log.capture(False, "ended")
    assert verify_file(path)
    records = read_records(path)
    assert [r["seq"] for r in records] == [1, 2, 3, 4]
    assert records[0]["prev_hash"] == "0" * 64
    assert all(records[i]["prev_hash"] == records[i - 1]["hash"] for i in range(1, 4))


def test_tampering_breaks_chain(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path, "sess-1")
    log.consent("p1", True)
    log.consent("p2", True)
    lines = path.read_text().splitlines()
    record = json.loads(lines[0])
    record["data"]["consented"] = False  # rewrite history
    lines[0] = json.dumps(record, sort_keys=True)
    path.write_text("\n".join(lines) + "\n")
    assert not verify_file(path)


def test_deletion_breaks_chain(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path, "sess-1")
    log.append("a", {})
    log.append("b", {})
    log.append("c", {})
    lines = path.read_text().splitlines()
    del lines[1]
    path.write_text("\n".join(lines) + "\n")
    assert not verify_file(path)
    assert verify_records(read_records(path)) is False


def test_session_writes_required_audit_events(tmp_path):
    path = tmp_path / "s.jsonl"
    audit = AuditLog(path, "sess-x")
    s = Session(approved_meeting="m", approved_recipients=["a@example.com"], audit=audit)
    s.admit([{"id": "p1", "name": "Alex"}])
    s.begin_consent()
    s.record_consent("p1")
    types = [r["type"] for r in read_records(path)]
    assert "disclosure" in types
    assert "consent" in types
    assert "capture.start" in types
    assert "state.change" in types
    disclosure = [r for r in read_records(path) if r["type"] == "disclosure"][0]
    assert disclosure["data"]["version"] == s.disclosure_version
    assert verify_file(path)
