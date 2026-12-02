# Approval gate

A paid attempt needs a record a human approved. The record states:

1. provider and model
2. output resolution
3. duration and mode
4. generation cost estimate
5. additional processing estimate
6. total estimate and approved maximum
7. available balance or budget, when known
8. remaining spending limit, when known

Unknown values are written as unknown, not guessed.

## What the gate refuses (`scripts/preflight/gate.py`)
| Situation | Result |
|---|---|
| Not approved, or not approved by a human | refused |
| Any change to provider, model, resolution, duration or mode | new approval required |
| Fresh estimate above the approved maximum | refused |
| Dollar approval for a credit spend, or the reverse | refused |
| Approval id or statement already used | refused |
| Further attempt without a human `retry` decision named in `retry_of` | refused: no automatic retry |
| Shot already dropped | refused |
| Known budget below 1.2 × the estimate | refused |

A failed generation does not authorize another one. A rejected request that cost nothing still leaves the decision with the human.

## Limits of a gate
It checks records. It cannot know whether the person who wrote an approval statement had the authority to, and it only protects spending that actually goes through it. A submission adapter should also default to dry run, require an explicit confirm flag, cap cost, send one request and never overwrite outputs.
