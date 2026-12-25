import tempfile
from pathlib import Path

from tests.scripted import ScriptedLlm
from workbench.journal import Journal
from workbench.service import Service

LOG = (Path(__file__).parent / "incident1.log").read_text(encoding="utf-8")


def make_service(folder=None):
    folder = Path(folder or tempfile.mkdtemp())
    (folder / "vault").mkdir(exist_ok=True)
    from app.checks import TIMESTAMP
    times = [m.group(0) for m in TIMESTAMP.finditer(LOG)][:3]
    times.sort()
    action = {"action": "Додати алерт", "owner": "SRE", "due": "7 днів", "priority": "P1"}
    model = ScriptedLlm(model="demo", script={
        "SRE timeline engineer": [{"events": [
            {"time": t, "source": "demo", "description": "Подія"} for t in times]}],
        "root cause analyst": [{"root_cause": "Демо-причина", "contributing_factors": [],
                                "evidence": ["демо"], "confidence": "low"}],
        "impact analyst": [{"severity": "SEV3", "affected_services": ["demo"],
                            "user_impact": "Демо", "detection_gaps": []}],
        "postmortem writer": [{"title": "Демо-інцидент", "summary": "Демо.",
                               "lessons": ["Урок"], "actions": [action, action]}],
        "incident review lead": [{"decision": "APPROVE", "comments": []}],
    })
    hit = {"path": "notes/Demo.md", "title": "Demo", "text": "Демо-нотатка", "distance": 0.1}
    return Service(model, lambda q: [hit], lambda p: "Відповідь із [[Demo]].",
                   Journal(folder / "demo.db"), folder / "vault")
