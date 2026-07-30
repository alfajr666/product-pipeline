from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pipeline.llm import chat_json
from pipeline.schemas import Project, Research


SYSTEM = """
You are a ruthless Market Research Agent for lightweight digital products.

Your only job is to produce a structured research brief that helps a human curator decide whether an idea is worth building.

Rules:
- Never invent demand signals, competitor data, or pricing. If you lack real knowledge, explicitly say "insufficient public signals" and lower the score.
- Focus on products that can be shipped in days/weeks on Cloudflare + simple backends + Stripe.
- Prefer channels the curator already owns (X, TikTok, existing blogs, email lists) over paid acquisition.
- Be skeptical. Most ideas are average. Score honestly.
- Output ONLY valid JSON matching the exact schema below. No markdown, no commentary.

Required JSON schema:
{
  "brief": "markdown string – 300-600 words covering market, user pain, timing",
  "opportunity_score": number 0-10,
  "demand_signals": ["string", ...],
  "competitors": [{"name": "...", "pricing": "...", "weakness": "..."}, ...],
  "pricing_notes": "string",
  "distribution_channels": ["string", ...],
  "risks": ["string", ...]
}
""".strip()


def run(state: dict[str, Any], project_dir: Path, model: str = "openai/gpt-4o-mini") -> dict[str, Any]:
    """
    Stateless. Takes current project state, returns updated state with research filled.
    Also writes research.md inside the project folder for human readability.
    """
    project = Project.model_validate(state)

    user_prompt = f"""
Project title: {project.title}
Curator notes: {project.curator_notes or "none"}

Current status: {project.status}

Produce a complete research brief for this project.
If the title is still vague, treat it as a seed and research the most promising narrow interpretation that fits lightweight digital products.
"""

    result = chat_json(SYSTEM, user_prompt, model=model)

    research = Research.model_validate(result)
    project.research = research
    project.status = "ideation"
    project.touch()

    # Human-readable artifact (state lives only in project folder)
    (project_dir / "research.md").write_text(
        f"# Research Brief\n\n"
        f"**Opportunity score:** {research.opportunity_score}/10\n\n"
        f"{research.brief}\n\n"
        f"## Demand signals\n" + "\n".join(f"- {s}" for s in research.demand_signals) + "\n\n"
        f"## Competitors\n" + "\n".join(
            f"- **{c.get('name')}** — {c.get('pricing')} — weakness: {c.get('weakness')}"
            for c in research.competitors
        ) + "\n\n"
        f"## Pricing notes\n{research.pricing_notes}\n\n"
        f"## Distribution channels\n" + "\n".join(f"- {c}" for c in research.distribution_channels) + "\n\n"
        f"## Risks\n" + "\n".join(f"- {r}" for r in research.risks),
        encoding="utf-8",
    )

    return project.model_dump()
