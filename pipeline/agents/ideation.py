from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from pipeline.llm import chat_json
from pipeline.schemas import Idea, Project


SYSTEM = """
You are an Ideation Agent specialized in lightweight digital products that can be prototyped and shipped in days, not months.

Constraints you must respect:
- Stack preference: Cloudflare Pages/Workers, Astro, simple Python/Node backends, Stripe, R2.
- No heavy mobile apps, no complex multi-tenant enterprise, no long content production pipelines unless the content is the product and already exists.
- Every idea must be grounded in the research brief provided.
- Prefer ideas that can leverage the curator’s existing audience channels (X, TikTok soft-life style, blogs).

Output ONLY valid JSON:
{
  "ideas": [
    {
      "title": "string",
      "one_liner": "string",
      "target_user": "string",
      "core_loop": "string – what the user does repeatedly",
      "monetization": "string",
      "effort_estimate": "S" | "M" | "L",
      "score": number 0-10,
      "why": "string – why this scores this high given the research"
    }
  ]
}

Generate 4–7 ideas. Be concrete. Reject vague or “AI wrapper with no wedge” ideas by giving them low scores.
""".strip()


def run(state: dict[str, Any], project_dir: Path, model: str = "openai/gpt-4o-mini") -> dict[str, Any]:
    project = Project.model_validate(state)

    research_summary = {
        "opportunity_score": project.research.opportunity_score,
        "brief": project.research.brief[:1200],
        "demand_signals": project.research.demand_signals,
        "distribution_channels": project.research.distribution_channels,
        "risks": project.research.risks,
    }

    user_prompt = f"""
Project: {project.title}
Curator notes: {project.curator_notes or "none"}

Research summary:
{json.dumps(research_summary, indent=2)}

Generate ranked product ideas that fit the research and the constraints.
"""

    result = chat_json(SYSTEM, user_prompt, model=model)

    ideas = []
    for raw in result.get("ideas", []):
        idea = Idea(
            id=str(uuid4()),
            title=raw["title"],
            one_liner=raw["one_liner"],
            target_user=raw["target_user"],
            core_loop=raw["core_loop"],
            monetization=raw["monetization"],
            effort_estimate=raw.get("effort_estimate", "M"),
            score=float(raw.get("score", 0)),
            why=raw.get("why", ""),
        )
        ideas.append(idea)

    # Sort by score descending
    ideas.sort(key=lambda i: i.score, reverse=True)
    project.ideas = ideas
    project.status = "prototype"  # ready for human to pick, but we leave selected_idea_id null
    project.touch()

    # Human-readable
    lines = ["# Ideas\n"]
    for i, idea in enumerate(ideas, 1):
        lines.append(f"## {i}. {idea.title}  (score {idea.score}/10, effort {idea.effort_estimate})")
        lines.append(f"**One-liner:** {idea.one_liner}")
        lines.append(f"**Target:** {idea.target_user}")
        lines.append(f"**Core loop:** {idea.core_loop}")
        lines.append(f"**Monetization:** {idea.monetization}")
        lines.append(f"**Why:** {idea.why}\n")
        lines.append(f"ID: `{idea.id}`\n")

    (project_dir / "ideas.md").write_text("\n".join(lines), encoding="utf-8")

    return project.model_dump()
