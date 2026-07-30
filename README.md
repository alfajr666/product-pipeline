# Product Pipeline Agents

Reusable, mostly-stateless fleet of agents for full-cycle digital product development.

**You act as curator.** Agents do the work. You only decide:

1. Which idea to prototype
2. Whether to promote a finished candidate to live (or kill it)

## Design Principles

- **Agents are pure / reusable** — they take state + project folder, return new state. No global memory.
- **State lives only inside a project folder** — `project.json` is the single source of truth + readable `.md` artifacts.
- **Human gates are explicit** — selection of idea and final live/kill decision stay with you.
- Works with any OpenAI-compatible endpoint (OpenRouter, Cloudflare AI Gateway, local Ollama/LM Studio, etc.).

## Quick Start

```bash
cd product-pipeline
python -m venv .venv
source .venv/bin/activate   # or Windows equivalent
pip install -r requirements.txt

# Set your key (OpenRouter example)
export OPENROUTER_API_KEY=sk-or-...
# or
export OPENAI_API_KEY=...
export OPENAI_BASE_URL=https://your-gateway.example.com/v1
```

### Create a project

```bash
python -m pipeline new "AI receipt → CSV tool for freelancers" \
  --notes "Target solopreneurs who hate bookkeeping. Prefer Cloudflare + Stripe."
```

This creates `projects/ai-receipt-csv-tool-for-freelancers/project.json`.

### Run the pipeline

```bash
# Automatically runs the next logical agent
python -m pipeline advance projects/ai-receipt-csv-tool-for-freelancers

# After ideation you must select an idea (human gate)
python -m pipeline select projects/... <idea-uuid>

# Continue
python -m pipeline advance projects/...

# Force a specific agent
python -m pipeline run projects/... research
python -m pipeline run projects/... evaluation --model anthropic/claude-3.5-sonnet
```

### Final decision (human gate)

```bash
python -m pipeline promote projects/... live --notes "Shipping this week"
# or
python -m pipeline promote projects/... killed --notes "Demand signals too weak"
```

### Inspect

```bash
python -m pipeline status projects/...
python -m pipeline list-projects
```

## Folder layout after a few stages

```
projects/my-product/
├── project.json          ← only stateful file
├── research.md
├── ideas.md
├── prototype.md
├── test_report.md
├── marketing.md
└── evaluation.md
```

## Agent order

1. `research` → fills research + moves to ideation
2. `ideation` → generates scored ideas
3. **Human selects idea**
4. `prototype` → concrete minimal plan
5. `shipping` → readiness / test report
6. `marketing` → lean 7–14 day plan
7. `evaluation` → adversarial ship / iterate / kill recommendation
8. **Human promotes or kills**

## Model routing tip

Cheap / local models are fine for research, shipping, evaluation.  
Use stronger models for ideation and prototype when the decision matters.

```bash
python -m pipeline advance ... --model openai/gpt-4o
# or local
export OPENAI_BASE_URL=http://localhost:11434/v1
export OPENAI_API_KEY=ollama
python -m pipeline advance ... --model llama3.1
```

## Extending

- All agents live in `pipeline/agents/` and export a pure `run(state: dict, project_dir: Path, model: str) -> dict`.
- Add a new agent → register it in `pipeline/agents/__init__.py` and extend the supervisor’s `advance()` logic if needed.
- Prompts are inside each agent file so you can tune them without touching the supervisor.

## Philosophy

This is intentionally simple. No heavy multi-agent framework, no shared vector memory, no automatic live deploys.  
The system stays cheap, auditable, and under your taste.
