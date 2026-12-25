
from typing import Literal

from pydantic import BaseModel, Field


class TimelineEvent(BaseModel):
    time: str = Field(description="Timestamp copied exactly as written in the log")
    source: str = Field(description="Service, host or person that produced the event")
    description: str = Field(description="What happened, one sentence")


class Timeline(BaseModel):
    events: list[TimelineEvent] = Field(
        description="3-15 key events in ascending time order")


class RootCause(BaseModel):
    root_cause: str = Field(description="Most probable root cause, 1-2 sentences")
    contributing_factors: list[str] = Field(description="0-4 contributing factors")
    evidence: list[str] = Field(
        description="1-5 facts from the timeline that support the cause, with time")
    confidence: Literal["low", "medium", "high"]


class Impact(BaseModel):
    severity: Literal["SEV1", "SEV2", "SEV3", "SEV4"] = Field(
        description="SEV1 = full outage, SEV4 = minor")
    affected_services: list[str] = Field(description="Services named in the log")
    user_impact: str = Field(description="What users experienced and for how long")
    detection_gaps: list[str] = Field(description="0-3 monitoring or alerting gaps")


class ActionItem(BaseModel):
    action: str = Field(description="Concrete, verifiable corrective action")
    owner: str = Field(description="Responsible role or person, e.g. 'DBA on-call'")
    due: str = Field(description="Deadline, e.g. '7 days' or a date")
    priority: Literal["P1", "P2", "P3"]


class Postmortem(BaseModel):
    title: str = Field(description="Short title of the incident")
    summary: str = Field(description="Blameless summary in 3-5 sentences")
    lessons: list[str] = Field(description="1-4 lessons learned")
    actions: list[ActionItem] = Field(description="2-6 action items")


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(description="Up to 5 specific changes for the writer")
