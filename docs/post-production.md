# Post-production disclosure

The goal is not model purity. The goal is production control.

A delivered clip may combine generated material with:
- optical-flow retiming
- compositing
- source-image blending
- grading
- standardization (frame rate, frame count, audio removal, black bars)

## Rules
- Keep the raw output unmodified and separate from every delivery file.
- List each intervention in the run record's `post_production`, and say whether it changes generated pixels.
- Screen and review the post-produced file again; a fix can introduce new faults.
- Do not use stabilization, sharpening or registration to hide a defect in a test meant to measure it.
- Say so when a delivered clip is not a pure model result.

See the [architectural motion example](../examples/architectural-motion/).
