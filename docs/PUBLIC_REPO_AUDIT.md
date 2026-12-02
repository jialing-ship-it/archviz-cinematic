# Public repository audit

How each area relates to the private production work.

| System area | Production source existed? | Public implementation | Notes |
|---|---|---|---|
| Source preflight and risk listing | Yes, as written risk tables per shot | Docs and brief `risks` | Client-specific tables not published |
| Container fitting | Yes: letterbox script; pillarbox done with an ffmpeg command | `containerize.py` handles both | Return-to-display filter was documented and tested, not part of recorded deliveries |
| Shot brief | Yes, as versioned Markdown prompt files | YAML schema | The structured form is a formalization made for this repository |
| Approval gate | Yes: approval in conversation; submit scripts with dry-run default, confirm flag, cost cap, single request, no retry, no overwrite | `gate.py` over records | Single-use approval was enforced in code in one later adapter; linking a retry to a review decision is new here |
| Provider submission | Yes, provider-specific scripts | Not published | Provider configuration only; a unified adapter is a design direction |
| Provider / model separation | Partly: a model registry | `providers.example.yaml` | Simplified; placeholder values |
| Technical screening | Yes | `screen_clip.py` | Rewritten and parameterized |
| Source-fidelity analysis | Yes | `source_fidelity.py` | Condensed |
| Delivery standardization | Yes | `normalize_delivery.py` | Generalized |
| Run records | Yes, JSON per run | Run record schema | New schema; private records not copied |
| Cost ledger | Yes, append-only, dollars and credits separate | `ledger.py` view over run records | No real figures |
| Review decisions | Yes, as written notes and a shot log | Review decision schema | The four-way schema formalizes recorded practice |
| Post-production | Yes: retiming, source blending, local repair, grading | Disclosure doc, run record field, synthetic example | Shot-specific scripts not published |
| Examples and media | Client work | Synthetic drawings and records | No client image or video |
| Tests | Yes, tied to private records | Written anew for public code | |

Code and documentation in this repository were written for it, with AI assistance, under the creative lead's direction.
