
import os

from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .context import make_context_node
from .nodes import (action_check, gate, intake, publish, reject,
                    timeline_check)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def build_workflow(model: BaseLlm | str, retriever=None) -> Workflow:
    a = build_agents(model)
    analysis = JoinNode(name="analysis")       
    context = make_context_node(retriever)
    return Workflow(
        name="incident_team",
        max_concurrency=2,                    
        edges=[
            ("START", intake),
            (intake, {"ok": context, "reject": reject}),
            (context, a["timeline"]),
            (a["timeline"], timeline_check),
            (timeline_check, {"ok": (a["root_cause"], a["impact"]),
                              "fix": a["timeline"], "abort": reject}),
            (a["root_cause"], analysis),
            (a["impact"], analysis),
            (analysis, a["writer"], action_check),
            (action_check, {"ok": a["reviewer"], "fix": a["writer"]}),
            (a["reviewer"], gate),
            (gate, {"revise": a["writer"], "publish": publish}),
        ],
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3)))

app = App(root_agent=root_agent, name="app")
