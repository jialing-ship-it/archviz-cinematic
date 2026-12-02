# Creative constraints

Generative motion begins with constraints.

## Source rules
1. Work from the original high-resolution render. Keep it; save changes as new versions.
2. Architecture and space stay faithful to the design: massing, bays, windows, roofs, roads, planting layout and camera perspective. Mood changes never add, remove or move objects.
3. A realistic, restrained cinematic look: stone, glass, metal and fabric read as themselves; avoid plastic surfaces, over-sharpening, exaggerated reflections and uniformly perfect detail.
4. Light has layers and follows the reference. Avoid an overall colour cast, clipping, heavy haze and implausible glow.
5. People belong to the scene: scale, motion, faces, hands, lighting and contact shadows. No duplicates, doll faces, beautification or cut-out edges.
6. Depth of field serves the space; blur never hides defects.
7. Keep proportions. Fit a wide format by scaling evenly and, where needed, extending the sides with natural joins. Never stretch buildings or people.

Sources may be prepared before animation (for example to unify visual style). Check the prepared file against these rules before spending on generation: anything wrong in the still is carried into the video.

## Shot brief fields
| Field | Meaning |
|---|---|
| `protected` | Must not change. At least one entry. |
| `allowed_motion` | The only things that may move. |
| `camera` | `locked` by default. A move must be described. |
| `lighting` | `preserve` by default. |
| `risks` | What is likely to go wrong, decided before spending. |

## Writing the motion
See the [prompt template](../prompts/shot-brief-template.md).
