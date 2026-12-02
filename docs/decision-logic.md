# Decision logic

```mermaid
flowchart TD
    G[Generation completed] --> T[Technical screening]
    T --> H[Human creative review]
    H --> Q{Does the result satisfy the shot brief?}
    Q -->|yes| A[Accept]
    Q -->|no| C{Is the failure controllable?}
    C -->|yes, by one targeted change| E[Estimate retry cost]
    E --> P{Human approval}
    P -->|approved| R[Retry once]
    P -->|declined| X[Drop]
    C -->|no| D{Is part of the result usable?}
    D -->|yes| F[Finish in post, then screen and review again]
    D -->|no| X
```

| Decision | Requires |
|---|---|
| `accept` | full-motion human viewing; written `accepted_limitations` if any criterion failed |
| `retry` | a `retry_plan` with exactly one change and an estimate; then a new approval |
| `drop` | a reason; the shot is closed to retries |
| `post_production` | a `post_plan`; every intervention listed in the run record |

Nothing retries by itself. If the same semantic error survives one targeted change, stop buying the same attempt: accept it knowingly, change the shot or the method, or drop it.
