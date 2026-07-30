from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from pipeline.schemas import Project, Status
from pipeline.supervisor import Supervisor

app = typer.Typer(help="Reusable, mostly-stateless product development agent fleet")
console = Console()

DEFAULT_MODEL = "openai/gpt-4o-mini"


@app.command()
def new(
    title: str = typer.Argument(..., help="Project title / seed idea"),
    notes: str = typer.Option("", "--notes", "-n", help="Initial curator notes"),
    priority: int = typer.Option(3, "--priority", "-p", min=1, max=5),
    base: Path = typer.Option(Path("projects"), "--base", help="Base folder for projects"),
):
    """Create a new project folder with fresh project.json (the only state)."""
    slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in title.lower()).strip("-")
    project_dir = base / slug
    project_dir.mkdir(parents=True, exist_ok=False)

    project = Project(title=title, curator_notes=notes, priority=priority)
    (project_dir / "project.json").write_text(
        json.dumps(project.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    console.print(f"[green]Created project[/green] → {project_dir}")
    console.print(f"ID: {project.id}")
    console.print("Next:  pipeline advance " + str(project_dir))


@app.command()
def status(
    project_dir: Path = typer.Argument(..., help="Path to project folder"),
):
    """Show current state of a project."""
    Supervisor(project_dir).status()


@app.command()
def advance(
    project_dir: Path = typer.Argument(..., help="Path to project folder"),
    model: str = typer.Option(DEFAULT_MODEL, "--model", "-m"),
):
    """
    Run the next logical agent for this project.
    Agents are pure; only the project folder holds state.
    """
    sup = Supervisor(project_dir, model=model)
    sup.advance()
    sup.status()


@app.command()
def run(
    project_dir: Path = typer.Argument(..., help="Path to project folder"),
    agent: str = typer.Argument(..., help="research | ideation | prototype | shipping | marketing | evaluation"),
    model: str = typer.Option(DEFAULT_MODEL, "--model", "-m"),
):
    """Force-run a specific agent (useful for re-runs)."""
    sup = Supervisor(project_dir, model=model)
    sup.run_agent(agent)
    sup.status()


@app.command()
def select(
    project_dir: Path = typer.Argument(..., help="Path to project folder"),
    idea_id: str = typer.Argument(..., help="UUID of the idea to select"),
):
    """Human gate: choose which idea moves to prototyping."""
    Supervisor(project_dir).select_idea(idea_id)
    Supervisor(project_dir).status()


@app.command()
def promote(
    project_dir: Path = typer.Argument(..., help="Path to project folder"),
    decision: str = typer.Argument(..., help="live | killed | iterate"),
    notes: str = typer.Option("", "--notes", "-n"),
):
    """Human gate: final decision after evaluation."""
    if decision not in ("live", "killed", "iterate"):
        raise typer.BadParameter("decision must be live | killed | iterate")

    status_map = {
        "live": Status.live,
        "killed": Status.killed,
        "iterate": Status.prototype,  # or marketing depending on taste
    }
    Supervisor(project_dir).set_status(status_map[decision].value, notes=notes)
    Supervisor(project_dir).status()


@app.command()
def list_projects(
    base: Path = typer.Option(Path("projects"), "--base"),
):
    """List all project folders."""
    if not base.exists():
        console.print("No projects yet.")
        return
    for d in sorted(base.iterdir()):
        if d.is_dir() and (d / "project.json").exists():
            p = Project.model_validate_json((d / "project.json").read_text())
            console.print(f"[bold]{d.name}[/bold]  →  {p.status.value}  ({p.title})")


if __name__ == "__main__":
    app()
