# Evidence and provenance

The production work behind this framework kept versioned prompts, generation records, local outputs, decision notes and shot constraints. The records here are shaped to answer:

| Question | Record |
|---|---|
| What input was used? | brief `source`, run `source_sha256` |
| What was requested? | approval `request`, prompt file and version |
| What did generation produce? | run `outputs`, raw and delivery separately |
| What did screening find? | screening report |
| What did the human reviewer decide? | review decision and reason |
| Was another paid attempt justified? | `retry_plan` and the next approval's `retry_of` |

## Historical record versus framework requirement
**Historical production record:** generation runs behind the observations in this repository used third-party image-to-video services available at the time (for example, Seedance 2.0 4K through an API aggregator).
**Framework requirement:** none of that. Any provider that accepts an approved request and returns a file can sit behind the gate.

Private records are not published, and no totals or success rates are derived from them.
