from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from rich.console import Console
from rich.table import Table

from pipeline.agents import AGENTS
from pipeline.schemas import Project, Status

console = Console()


class Supervisor:
    """
    Stateful only while operating on a specific project folder.
    Agents themselves remain pure / reusable.
    """

    def __init__(self, project_dir: Path, model: str = "openai/gpt-4o-mini"):
        self.project_dir = project_dir.resolve()
        self.model = model
        self.state_path = self.project_dir / "project.json"

        if not self.project_dir.exists():
            raise FileNotFoundError(f"Project folder does not exist: {self.project_dir}")

        if not self.state_path.exists():
            raise FileNotFoundError(f"No project.json found in {self.project_dir}")

    def load(self) -> Project:
        data = json.loads(self.state_path.read_text(encoding="utf-8"))
        return Project.model_validate(data)

    def save(self, project: Project) -> None:
        project.touch()
        self.state_path.write_text(
            json.dumps(project.model_dump(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def status(self) -> None:
        p = self.load()
        table = Table(title=f"Project: {p.title}")
        table.add_column("Field")
        table.add_column("Value")
        table.add_row("ID", p.id)
        table.add_row("Status", p.status.value)
        table.add_row("Priority", str(p.priority))
        table.add_row("Selected idea", p.selected_idea_id or "—")
        table.add_row("Opportunity score", str(p.research.opportunity_score))
        table.add_row("Ideas count", str(len(p.ideas)))
        table.add_row("Recommendation", p.evaluation.recommendation or "—")
        table.add_row("Updated", p.updated_at)
        console.print(table)

        if p.curator_notes:
            console.print(f"\n[bold]Curator notes:[/bold] {p.curator_notes}")

    def run_agent(self, agent_name: str) -> Project:
        if agent_name not in AGENTS:
            raise ValueError(f"Unknown agent: {agent_name}. Available: {list(AGENTS)}")

        project = self.load()
        console.print(f"[bold blue]→ Running {agent_name} agent...[/bold blue]")

        agent_mod = AGENTS[agent_name]
        updated_dict = agent_mod.run(project.model_dump(), self.project_dir, model=self.model)

        updated = Project.model_validate(updated_dict)
        self.save(updated)

        console.print(f"[green]✓ {agent_name} finished. New status: {updated.status.value}[/green]")
        return updated

    def advance(self) -> Project:
        """
        Automatically run the next logical agent based on current status.
        Stops and asks for human input when selection or live decision is required.
        """
        p = self.load()

        if p.status == Status.research:
            return self.run_agent("research")

        if p.status == Status.ideation:
            return self.run_agent("ideation")

        if p.status == Status.prototype:
            if not p.selected_idea_id:
                console.print(
                    "[yellow]Human gate: select an idea first.[/yellow]\n"
                    "Use:  pipeline select <project_dir> <idea_id>"
                )
                return p
            return self.run_agent("prototype")

        if p.status == Status.staging:
            return self.run_agent("shipping")

        if p.status == Status.marketing:
            return self.run_agent("marketing")

        if p.status == Status.evaluation:
            return self.run_agent("evaluation")

        if p.status in (Status.live, Status.killed):
            console.print(f"[cyan]Project is already {p.status.value}. No further automatic steps.[/cyan]")
            return p

        console.print(f"[red]Unknown status: {p.status}[/red]")
        return p

    def select_idea(self, idea_id: str) -> Project:
        p = self.load()
        if not any(i.id == idea_id for i in p.ideas):
            raise ValueError(f"Idea id {idea_id} not found")
        p.selected_idea_id = idea_id
        p.status = Status.prototype
        self.save(p)
        console.print(f"[green]Selected idea {idea_id}. Status → prototype[/green]")
        return p

    def set_status(self, status: str, notes: Optional[str] = None) -> Project:
        p = self.load()
        p.status = Status(status)
        if notes:
            p.curator_notes = (p.curator_notes + "\n" + notes).strip()
        self.save(p)
        console.print(f"[green]Status set to {status}[/green]")
        return p
