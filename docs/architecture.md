# Architecture

The framework is a set of records with rules between them, plus small local tools. Judgment stays with people.

```mermaid
flowchart LR
    B[Shot brief] --> A[Approval]
    A --> R[Run record]
    R --> S[Screening report]
    S --> D[Review decision]
    D -->|retry| A
    R --> L[Cost view]
```

| Component | Role | Code |
|---|---|---|
| Records and schemas | The shared language of a shot | `schemas/`, `scripts/records/` |
| Gate | Refuses a paid attempt that is not exactly approved | `scripts/preflight/` |
| Media tools | Fit a source into a canvas; standardize a delivery copy | `scripts/media/` |
| Screening | Measures files and frames | `scripts/qc/` |
| Provider configuration | Keeps vendor facts out of the production criteria | `configs/providers.example.yaml` |

## Who does what

| Stage | Tools | Human |
|---|---|---|
| Source preflight | read size and format, fit the canvas | judges whether the source is worth animating |
| Shot brief | help draft | decides what is protected and what may move |
| Gate | recomputes the estimate, checks rules | approves or declines |
| Generation | external service | none during the attempt |
| Screening | measures | reads the flags |
| Review | contact sheets and difference measures can help | watches in motion and decides |

## Model and provider separation

Production criteria (the brief, the gate, review) name no vendor. A provider entry holds only a model name, billing unit, price basis and limits.

**Design direction, not a finished abstraction:** this repository has no unified submission interface. Production work used provider-specific submission scripts, which are not published. An adapter you add should accept an approved request, send it once, and write a run record whatever happens.
