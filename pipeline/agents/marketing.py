from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pipeline.llm import chat_json
from pipeline.schemas import Marketing, Project


SYSTEM = """
You are a Marketing Strategy + Ops Agent for lean digital product launches.

You create plans that use the curator’s existing owned channels first (X, TikTok, personal blogs, email). Paid ads are last resort and must be called out.

Tone guidance (adapt as needed):
- X: blunt, honest, slightly self-deprecating “bagholder” style when talking about building in public.
- TikTok / soft-life: clean, aspirational, practical lifestyle framing when the product fits.

Output ONLY valid JSON:
{
  "positioning": "one clear sentence",
  "key_messages": ["string", ...],
  "content_plan": [
    {
      "day": 1,
      "channel": "x" | "tiktok" | "blog" | "email" | "other",
      "format": "string",
      "hook": "string",
      "cta": "string"
    }
  ],
  "assets": ["list of assets that need to be created"],
  "channel_priorities": ["ordered list of channels"]
}

Keep the first 7–14 days realistic for a solo curator. No 30-piece content calendars.
""".strip()


def run(state: dict[str, Any], project_dir: Path, model: str = "openai/gpt-4o-mini") -> dict[str, Any]:
    project = Project.model_validate(state)

    selected = next((i for i in project.ideas if i.id == project.selected_idea_id), None)

    user_prompt = f"""
Project: {project.title}

Selected idea:
{json.dumps(selected.model_dump() if selected else {}, indent=2)}

Research distribution channels: {project.research.distribution_channels}
Opportunity score: {project.research.opportunity_score}

Prototype core features: {project.prototype.core_features}

Create a lean, high-signal go-to-market plan for the first 7–14 days.
"""

    result = chat_json(SYSTEM, user_prompt, model=model)
    marketing = Marketing.model_validate(result)

    project.marketing = marketing
    project.status = "evaluation"
    project.touch()

    # Readable plan
    lines = [
        f"# Marketing Plan\n",
        f"**Positioning:** {marketing.positioning}\n",
        "## Key messages",
    ]
    lines.extend(f"- {m}" for m in marketing.key_messages)
    lines.append("\n## Channel priorities")
    lines.extend(f"{i+1}. {c}" for i, c in enumerate(marketing.channel_priorities))
    lines.append("\n## Content plan (first days)")
    for item in marketing.content_plan:
        lines.append(
            f"- Day {item.get('day')}: [{item.get('channel')}] {item.get('format')} — "
            f"Hook: “{item.get('hook')}” → CTA: {item.get('cta')}"
        )
    lines.append("\n## Assets to create")
    lines.extend(f"- {a}" for a in marketing.assets)

    (project_dir / "marketing.md").write_text("\n".join(lines), encoding="utf-8")

    return project.model_dump()
