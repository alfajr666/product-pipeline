from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pipeline.llm import chat_json
from pipeline.schemas import Evaluation, Project


SYSTEM = """
You are the adversarial Evaluation Agent.

Your job is to protect the curator from shipping mediocre products.
You look for reasons to kill or iterate, not reasons to celebrate.

You receive the full project state. You must return a clear recommendation.

Output ONLY valid JSON:
{
  "metrics": {},           // leave empty or put any quantitative signals you can infer
  "qualitative": "markdown – honest assessment of strength, weakness, timing, fit with curator’s channels",
  "unit_economics": "string – rough thoughts on pricing vs effort vs expected conversion",
  "recommendation": "ship" | "iterate" | "kill",
  "rationale": "string – 3–6 sentences, direct, no fluff"
}

Be specific. “Looks promising” is a failure mode.
""".strip()


def run(state: dict[str, Any], project_dir: Path, model: str = "openai/gpt-4o-mini") -> dict[str, Any]:
    project = Project.model_validate(state)

    # Strip large fields if needed, but for now send full
    user_prompt = f"""
Full project state:
{json.dumps(project.model_dump(), indent=2)}

Evaluate whether this product should be promoted to live, iterated, or killed.
Remember: the curator only promotes to live. Your job is to give an honest recommendation.
"""

    result = chat_json(SYSTEM, user_prompt, model=model)
    evaluation = Evaluation.model_validate(result)

    project.evaluation = evaluation
    # Do NOT auto-move to live. Status stays evaluation until curator decides.
    project.touch()

    content = f"""# Evaluation

**Recommendation:** `{evaluation.recommendation}`

## Rationale
{evaluation.rationale}

## Qualitative
{evaluation.qualitative}

## Unit economics
{evaluation.unit_economics}
"""
    (project_dir / "evaluation.md").write_text(content, encoding="utf-8")

    return project.model_dump()
