# Failure modes

Anonymized patterns observed in production work. They describe particular shots and tool versions at the time; they are not statements about what any model can do.

## Semantic object motion
A static decorative sculpture changed pose. Describing the exact pose and calling it motionless did not hold on a second attempt. A local repair was assessed and not done, because people crossed in front of the object and the scene changed brightness over time. The clip was not approved.
**Lesson:** stable framing does not guarantee semantic correctness.

## Mechanical and crowd motion
On an escalator shot, steps stayed still or ran the wrong way and riders behaved implausibly. A first review on sampled frames had passed it. Reviewing every frame, and the creative lead's own viewing, found the faults. A more specific second attempt improved some riders but not the machinery.
**Decision:** drop instead of continuing paid retries.
**Lesson:** human and mechanical motion require full temporal review.

## Excessive architectural motion
A requested very small turn of a hero object became a large one that changed the apparent building form. On the same hero subject, variants of the keyframe setup fixed the end points but not the path between them. The cut prepared for review used only the usable opening seconds, retimed with optical flow, with an overlay restored from the source image.
**Decision:** use limited usable motion and post-production intervention instead of open-ended regeneration.
**Lesson:** post-production can be a production strategy, not merely a rescue step.

## Other recurring patterns
| Pattern | What helped, or did not |
|---|---|
| A requested subtle camera move came out much larger | default to a locked camera; warn before asking for a move |
| Loose lighting wording re-lit the scene | pin colour, brightness and direction to the first frame |
| Empty foregrounds and empty interiors gained people | name each area as empty; one targeted change fixed edge entrants in one case, with new small defects the reviewer accepted |
| Seated or small groups drifted away | give each group its own stay-in-place sentence |
| Counts of similar moving objects were not held | do not promise counts from wording alone |
| First frames differed from the following frames | measure and trim them before looping or retiming |
| A tool inferred a spatial error from 2D overlap | the reviewer corrected it: a foreground element hid the surface behind it |
| A local repair shifted brightness after re-encoding | run an identity pass first: no edit must equal the normal export |
