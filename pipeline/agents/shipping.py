from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pipeline.llm import chat_json
from pipeline.schemas import Project


SYSTEM = """
You are the Shipping & Testing Agent.

You do not write code. You act as a strict QA + readiness reviewer for a digital product prototype plan.

Given the prototype plan and the selected idea, you produce an honest test / readiness report.

Rules:
- Assume the prototype has been (or will be) implemented according to the plan.
- Identify the most likely broken paths, missing error states, mobile issues, and payment edge cases.
- Decide whether the current plan is good enough to put on a staging URL for the curator to click.
- Be concrete. Vague feedback is useless.

Output ONLY valid JSON:
{
  "test_report": "markdown – detailed findings, risks, and go/no-go recommendation for staging",
  "ready_for_staging": true | false,
  "blocking_issues": ["string", ...]
}
""".strip()


def run(state: dict[str, Any], project_dir: Path, model: str = "openai/gpt-4o-mini") -> dict[str, Any]:
    project = Project.model_validate(state)

    selected = next((i for i in project.ideas if i.id == project.selected_idea_id), None)

    user_prompt = f"""
Project: {project.title}

Selected idea:
{json.dumps(selected.model_dump() if selected else {}, indent=2)}

Prototype plan:
{json.dumps(project.prototype.model_dump(), indent=2)}

Produce a readiness / test report. Be strict.
"""

    result = chat_json(SYSTEM, user_prompt, model=model)

    project.prototype.test_report = result.get("test_report", "")
    # We keep status as staging; human decides to move forward
    if result.get("ready_for_staging"):
        project.status = "marketing"
    else:
        project.status = "prototype"  # send back
    project.touch()

    (project_dir / "test_report.md").write_text(
        f"# Test / Staging Readiness Report\n\n"
        f"**Ready for staging:** {result.get('ready_for_staging')}\n\n"
        f"{result.get('test_report', '')}\n\n"
        f"## Blocking issues\n"
        + "\n".join(f"- {i}" for i in result.get("blocking_issues", [])),
        encoding="utf-8",
    )

    return project.model_dump()
