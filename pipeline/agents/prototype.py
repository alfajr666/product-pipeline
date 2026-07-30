from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pipeline.llm import chat_json
from pipeline.schemas import Project, Prototype


SYSTEM = """
You are a Prototyping Agent for extremely fast digital product shipping.

You produce a concrete, minimal prototype plan that a competent developer (or the curator) can turn into a working staging URL in 1–3 days of focused work.

Hard constraints:
- Prefer Cloudflare Pages + Workers + R2 + Astro or simple static + Workers.
- Stripe for payments if monetization is needed.
- No over-engineering. No auth systems unless absolutely required for the core loop.
- Explicitly list what can be mocked vs what must be real.

Output ONLY valid JSON:
{
  "repo_structure": "markdown tree of files/folders",
  "tech_stack": ["string", ...],
  "core_features": ["string – the absolute minimum that makes the product usable", ...],
  "known_gaps": ["string – things left for later", ...],
  "staging_notes": "markdown – how to run locally and what ‘done’ looks like for staging",
  "test_report": ""  // leave empty; shipping agent will fill this
}
""".strip()


def run(state: dict[str, Any], project_dir: Path, model: str = "openai/gpt-4o-mini") -> dict[str, Any]:
    project = Project.model_validate(state)

    if not project.selected_idea_id:
        raise ValueError("No idea selected. Curator must set selected_idea_id before prototyping.")

    selected = next((i for i in project.ideas if i.id == project.selected_idea_id), None)
    if not selected:
        raise ValueError(f"selected_idea_id {project.selected_idea_id} not found in ideas list")

    user_prompt = f"""
Project: {project.title}

Selected idea:
{json.dumps(selected.model_dump(), indent=2)}

Research opportunity score: {project.research.opportunity_score}
Key distribution channels: {project.research.distribution_channels}

Produce a minimal, shippable prototype plan.
"""

    result = chat_json(SYSTEM, user_prompt, model=model)
    proto = Prototype.model_validate(result)

    project.prototype = proto
    project.status = "staging"
    project.touch()

    # Write readable plan
    content = f"""# Prototype Plan

## Selected idea
**{selected.title}**  
{selected.one_liner}

## Tech stack
{chr(10).join(f"- {t}" for t in proto.tech_stack)}

## Repo structure
```
{proto.repo_structure}
```

## Core features (must ship)
{chr(10).join(f"- {f}" for f in proto.core_features)}

## Known gaps (explicitly deferred)
{chr(10).join(f"- {g}" for g in proto.known_gaps)}

## Staging notes
{proto.staging_notes}
"""
    (project_dir / "prototype.md").write_text(content, encoding="utf-8")

    return project.model_dump()
