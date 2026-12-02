# Shot prompt template

Write the [brief](../schemas/shot-brief.schema.json) first; the prompt translates it. Version the file: `<shot_id>_v01.md`.

Keep: source and hash · risk table · settings and estimate · `## Prompt` · after a run, `## Run` with charge, outputs, screening and decision.

## Prompt
```text
Preserve the first frame exactly in composition, lighting and every design element: [architecture, materials, signage, furniture].
Camera: [The camera does not move at all, and the framing is identical from the first frame to the last.]
People: The people in the first frame are the only people in the clip. [each group: where, what, direction, how far]. [seated groups] stay seated in place.
Environment: [foliage, water, reflections, traffic, each with direction and pace].
Fixed: [objects, lettering, empty rooms] stay exactly as they are.
Light: The colour, brightness and direction of the light stay exactly as in the first frame.
[If the canvas has bars: The black bars stay pure black and completely empty.]
Avoid: [a short list of the likely failures].
```

## Habits that came from mistakes
- Say what happens, then keep the avoid list short.
- Give direction and distance, not "moves subtly" or "a few steps".
- Name every open or empty area that should stay empty.
- Change one thing per retry, and only after approval.
