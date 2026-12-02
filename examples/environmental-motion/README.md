# Environmental motion: retry, then drop

> **Synthetic example.** Modeled on a pattern seen in production work. The source and clips are drawings made by `scripts/media/make_synthetic_sample.py`; IDs, costs and verdicts are illustrative and are not copies of production records. The screening report is the real output of `scripts/qc/screen_clip.py` on the synthetic clip.

Attempt 1 passes screening and fails review: a static object moved. A human chooses **retry** with exactly one change, and a new approval is required. Attempt 2 shows the same error, so the human chooses **drop**.

Lesson: stable framing does not guarantee semantic correctness.
