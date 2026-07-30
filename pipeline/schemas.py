from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class Status(str, Enum):
    research = "research"
    ideation = "ideation"
    prototype = "prototype"
    staging = "staging"
    marketing = "marketing"
    evaluation = "evaluation"
    live = "live"
    killed = "killed"


class Research(BaseModel):
    brief: str = ""
    opportunity_score: float = Field(0.0, ge=0, le=10)
    demand_signals: list[str] = Field(default_factory=list)
    competitors: list[dict[str, Any]] = Field(default_factory=list)
    pricing_notes: str = ""
    distribution_channels: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class Idea(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    one_liner: str
    target_user: str
    core_loop: str
    monetization: str
    effort_estimate: str = "M"  # S / M / L
    score: float = Field(0.0, ge=0, le=10)
    why: str = ""


class Prototype(BaseModel):
    repo_structure: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    core_features: list[str] = Field(default_factory=list)
    known_gaps: list[str] = Field(default_factory=list)
    staging_notes: str = ""
    test_report: str = ""


class Marketing(BaseModel):
    positioning: str = ""
    key_messages: list[str] = Field(default_factory=list)
    content_plan: list[dict[str, Any]] = Field(default_factory=list)
    assets: list[str] = Field(default_factory=list)
    channel_priorities: list[str] = Field(default_factory=list)


class Evaluation(BaseModel):
    metrics: dict[str, Any] = Field(default_factory=dict)
    qualitative: str = ""
    unit_economics: str = ""
    recommendation: str = "iterate"  # ship | iterate | kill
    rationale: str = ""


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    status: Status = Status.research
    created_at: str = Field(default_factory=utcnow)
    updated_at: str = Field(default_factory=utcnow)
    curator_notes: str = ""
    priority: int = Field(3, ge=1, le=5)

    research: Research = Field(default_factory=Research)
    ideas: list[Idea] = Field(default_factory=list)
    selected_idea_id: Optional[str] = None
    prototype: Prototype = Field(default_factory=Prototype)
    marketing: Marketing = Field(default_factory=Marketing)
    evaluation: Evaluation = Field(default_factory=Evaluation)

    def touch(self) -> None:
        self.updated_at = utcnow()
