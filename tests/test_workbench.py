from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.demo import LOG, make_service
from workbench.exporter import save_to_inbox, to_markdown

APP = str(Path(__file__).parent / "demo_app.py")


def test_export_format():
    md = to_markdown("# T\n\ntext", [{"title": "Demo"}])
    assert md.startswith("---\ntags: [postmortem]") and "[[Demo]]" in md


def test_inbox_requires_confirmation(tmp_path):
    with pytest.raises(PermissionError):
        save_to_inbox(tmp_path, "# T", False)
    assert not (tmp_path / "Inbox").exists()


def test_inbox_never_overwrites(tmp_path):
    a, b = save_to_inbox(tmp_path, "# T\n1", True), save_to_inbox(tmp_path, "# T\n2", True)
    assert a != b and a.read_text().endswith("1")


def test_journal_rating_and_csv(tmp_path):
    journal = make_service(tmp_path).journal
    journal.rate(journal.add("chat", "q", 1, 1, "ok"), 1)
    assert journal.rows()[0]["rating"] == 1 and journal.csv().startswith("id,")


def test_answer_has_sources(tmp_path):
    assert make_service(tmp_path).ask("q")["sources"][0]["path"] == "notes/Demo.md"


def test_context_and_reviewer(tmp_path):
    service = make_service(tmp_path)
    result = service.run_team(LOG)
    assert result["status"] == "approved"
    assert "incident review lead" in service.model.calls
    assert any("Демо-нотатка" in i for i in service.model.instructions)
    assert service.journal.rows()[0]["llm_calls"] == 5


def test_ui_tabs_and_chat():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert len(at.tabs) == 3
    at.text_input(key="question").input("q")
    at.button[0].click().run()
    assert any("[[Demo]]" in m.value for m in at.markdown)


def test_ui_team_and_human_in_loop():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_area(key="log").input(LOG)
    at.button(key="run").click().run()
    assert at.button(key="save").disabled
    inbox = at.session_state.service.vault / "Inbox"
    assert not inbox.exists()
    at.checkbox[0].check().run()
    at.button(key="save").click().run()
    assert len(list(inbox.glob("*.md"))) == 1


def test_missing_config(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("OBSIDIAN_VAULT", "")
    app = str(Path(__file__).parents[1] / "streamlit_app.py")
    at = AppTest.from_file(app).run()
    assert "Відсутня конфігурація" in at.error[0].value


def test_bad_log_rejected(tmp_path):
    assert make_service(tmp_path).run_team("коротко")["status"] == "rejected"


def test_filename_identifies_incident(tmp_path):
    md = "# Збій DNS\n- **2026-12-15T10:11** подія"
    assert make_service(tmp_path).filename(md) == "2026-12-15-Збій-DNS.md"


def test_rating_criteria_shown():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_area(key="log").input(LOG)
    at.button(key="run").click().run()
    assert any("👎" in c.value for c in at.caption)
