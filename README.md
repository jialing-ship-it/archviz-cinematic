# Archviz Cinematic

**A human-in-the-loop generative production framework for architectural visualization.**

In architectural visualization, a visually impressive AI video can still be unusable if generation alters architecture, composition, materials, signage, lighting or physical behaviour.

So instead of treating generation as a one-step creative tool, this framework treats every shot as a controlled production decision: constraints are written first, a human approves each paid attempt, tools screen the result, and a human decides what happens next.

This is a public reference implementation of that system. It is not an autonomous agent, a prompt collection or a model comparison.

## Why this matters

A render is a design statement. When a generator bends a facade, rewrites lettering, adds people or turns a building, the clip stops representing the project, and the problem often surfaces late: in the edit, in a review or on a large screen. Each new attempt also costs money, so "just regenerate" is a spending decision.

## What the framework controls

| Question | Where it is answered |
|---|---|
| What must remain unchanged? | `protected` in the [shot brief](schemas/shot-brief.schema.json) |
| What may move? | `allowed_motion`, `camera`, `lighting` |
| When is generation allowed? | The [approval gate](docs/approval-gates.md) |
| How is spend approved? | An estimate and a maximum, per attempt, in dollars or credits |
| How are outputs screened? | [Technical screening](docs/qc.md) of file and frame measurements |
| When do humans review? | Always: full-motion viewing is required to accept |
| Accept, retry, drop or finish in post? | A recorded [human decision](docs/decision-logic.md) |

## Production value

- **Reduce production risk.** Identify unusable behaviour before it compounds downstream.
- **Control generation spend.** Include estimated cost in retry and stop decisions rather than regenerating by default.
- **Make judgment repeatable.** Turn creative standards into explicit shot criteria and production gates.
- **Stay model-agnostic.** Separate production criteria from any single generation tool.

These are design goals, not measured returns.

## How a shot moves through it

```mermaid
flowchart TD
    A[Source render] --> B[Source preflight]
    B --> C[Shot brief]
    C --> D[Protected and allowed motion]
    D --> E[Prompt and provider configuration]
    E --> F{Cost and approval gate}
    F -->|approved, one attempt| G[Generation]
    F -->|not approved| S[Stop]
    G --> H[Technical screening]
    H --> I[Human full-motion review]
    I --> J{Accept, retry, drop or post}
    J -->|post| K[Post-production, screened and reviewed again]
    J -->|retry| F
    J -->|accept or drop| L[Production record]
    K --> L

    classDef tool fill:#eef2f6,stroke:#7a8794,color:#111
    classDef both fill:#ffffff,stroke:#3d5a80,color:#111,stroke-width:2px
    classDef human fill:#fdf1dc,stroke:#9a6b12,color:#111,stroke-width:2px
    class G,H tool
    class A,B,C,D,E,K,L both
    class F,I,J,S human
```

**Grey:** tool-assisted. **Blue outline:** human with tools. **Amber:** human decision. The path back from *retry* goes through the gate: a new approval, never an automatic loop.

## Start from constraints

```yaml
shot_id: synthetic_facade_01
intent:
  goal: controlled environmental motion with a locked camera
protected:
  - architectural geometry
  - camera composition
  - facade proportions
  - signage
  - material relationships
allowed_motion:
  - vegetation
  - reflections
  - existing pedestrians
camera:
  behavior: locked
lighting:
  behavior: preserve
risks:
  - facade deformation
  - lettering mutation
  - new pedestrians
  - camera drift
```

## One approval, one attempt

```yaml
approval_id: appr-synthetic_facade_01-01
shot_id: synthetic_facade_01
request:
  provider: example-provider
  model: example-video-model
  duration_seconds: 5
  output_resolution: 3840x2160
  mode: image-to-video
estimate: {unit: usd, generation: 2.50, additional: 0.0, total: 2.50}
approval:
  status: approved
  approved_attempts: 1
  approved_by: human
  max_total: 3.00
```

All values are illustrative. The [gate](scripts/preflight/gate.py) refuses a changed request, an estimate above the maximum, a reused approval, and any further attempt that is not backed by a human `retry` decision. Nothing in this repository submits a generation request.

## Screening is not review

> Technical screening can flag anomalies, but it does not replace full-motion human review.

Two of the synthetic examples pass every measurable check and still fail: a static object changes pose, and riders travel over stairs that do not move.

## Two failures that shaped it

**A static sculpture moved.** The camera held still and the file was technically fine, but a decorative object changed pose. A targeted wording change did not hold, and the clip was not approved.
*Stable framing does not guarantee semantic correctness.*

**An escalator stayed wrong.** Step motion and rider direction remained implausible after a second, more specific attempt. The shot was dropped instead of buying further retries. An earlier sampled-frame check had passed it; viewing in motion did not.
*Human and mechanical motion require full temporal review.*

More patterns, including a case finished in post: [failure modes](docs/failure-modes.md).

## Worked examples

| Example | Screening | Human decision |
|---|---|---|
| [Locked camera](examples/locked-camera/) | pass | accept |
| [Environmental motion](examples/environmental-motion/) | pass | retry, then drop |
| [Architectural motion](examples/architectural-motion/) | fail | finish in post, disclosed |
| [Failure review](examples/failure-review/) | pass | drop |

Each links brief, approval, request, output metadata, screening report and decision. The media are synthetic drawings, so no client material is involved.

## My role

**Creative Director / AI Production Lead.** I defined creative intent, protected versus allowed motion and shot-specific constraints; decided the generation strategy and approval gates; evaluated cost before paid generation; directed creative review and the accept / retry / drop calls; directed post-production; and designed the production framework.

**Client and external architectural team:** the original architectural models, source renders and architectural design decisions. I did not create those, and none of them are in this repository.

**AI-assisted tools** supported visual preparation, prompt development, generation, technical implementation (including this code), technical screening and record handling. Human judgment remained responsible for creative acceptability.

## Try it

Python 3.11+ and `ffmpeg` / `ffprobe`. No API key and no paid service.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python -m scripts.records.validate examples/
```

```bash
.venv/bin/python -m scripts.preflight.preflight examples/locked-camera/shot-brief.yaml --approval examples/locked-camera/approval.yaml
```

```bash
.venv/bin/python -m scripts.media.make_synthetic_sample media/
```

```bash
.venv/bin/python -m scripts.qc.screen_clip media/synthetic_push_in.mp4 --people
```

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

Real generation needs a paid external service. You would write that adapter yourself and call it only after the gate opens.

## What is here

| Folder | Contents |
|---|---|
| [`docs/`](docs/) | Architecture, workflow, constraints, gates, QC, decisions, cost, failures, post-production, limits |
| [`schemas/`](schemas/) | JSON Schemas for shot brief, approval, run record, review decision |
| [`configs/`](configs/) | Framework rules, provider placeholders, screening thresholds |
| [`scripts/`](scripts/) | Preflight and gate, record validation and cost view, media standardization, screening |
| [`examples/`](examples/) | Four synthetic, linked production cases |
| [`prompts/`](prompts/) | A shot-brief writing template and one anonymized example |
| [`tests/`](tests/) | Rules and tools, checked on synthetic media |

How this public version relates to the production work: [public repository audit](docs/PUBLIC_REPO_AUDIT.md). What it does not claim: [limitations](docs/limitations.md).

## Portfolio case study

[jialing-hu.com — Archviz Cinematic](https://www.jialing-hu.com/#/project/9)

The portfolio case covers creative direction, production decisions and commercial context. This repository covers system design, controls, schemas and reproducibility.

## License

Copyright (c) 2026 Jialing Hu.

- Code and software components (including schemas and configuration): [MIT](LICENSE).
- Documentation, diagrams and original written materials: [CC BY 4.0](LICENSE-docs.md).
- Client-owned and third-party materials are excluded. None are included, and no client-owned architectural work is licensed here.
