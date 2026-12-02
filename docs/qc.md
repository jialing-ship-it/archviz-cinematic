# Quality control

> Technical screening can flag anomalies, but it does not replace full-motion human review.

## Technical screening (`scripts/qc/screen_clip.py`)
Resolution, frame rate, decoded frame count, duration, codec, audio presence, file readability, letterbox bars, camera drift by phase correlation (whole frame and quadrants), brightness flicker and sharpness change. Thresholds live in `configs/qc.example.yaml`.

## Source fidelity (`scripts/qc/source_fidelity.py`)
Analysis only; it never alters a clip.
- Source to first frame and to last frame: was the supplied picture preserved?
- Camera movement fitted on every frame, and how far the corners travel.
- Whether motion in the second half undoes the first.

A clip can be steady from its first to its last frame and still have regenerated the building. These are two separate questions.

## Human creative review
Watch in motion and judge: architectural integrity, semantic correctness, camera behaviour, temporal continuity, human motion, mechanical motion, reflections, lighting continuity, material fidelity, signage, and whether the result fulfils the brief. Use `unconfirmed` when a judgment is not possible.

## Reading evidence carefully
- Sampled frames are not enough for stairs, walkways or dense crowds.
- Overlap on screen is not contact in space: planting in front of a road hides what is behind it. Without depth evidence, record *unconfirmed*.
- A resolution of 3840×2160 says nothing about native detail. Do not claim native 4K from the file alone.
- When numbers and the reviewer's viewing disagree, investigate; the reviewer decides.
