import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "core"))
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "bot"))

def test_core_imports():
    import openseat
    assert openseat.__version__

def test_transport_types():
    import transport
    cfg = transport.SessionConfig(meeting_url="https://meet.google.com/abc-def-ghi",
                                  display_name="Consultantly", intro_line="hi")
    assert cfg.scribe_only and cfg.consent_mode == "announce"

def test_licensing_files_present():
    root = pathlib.Path(__file__).parent.parent
    assert (root / "LICENSE-GPLv3").read_text().startswith("\n                    GNU GENERAL PUBLIC LICENSE") or "GNU GENERAL PUBLIC LICENSE" in (root / "LICENSE-GPLv3").read_text()[:200]
    assert "Business Source License" in (root / "bot" / "LICENSE-BUSL").read_text()
    assert "MIT License" in (root / "third_party" / "agentcall" / "LICENSE-MIT").read_text()
    assert "pattern-ai-labs/agentcall" in (root / "LICENSING.md").read_text()
