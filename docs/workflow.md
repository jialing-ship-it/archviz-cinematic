# Workflow

## Prepare
1. **Inspect the source.** Work from the original high-resolution file, never a preview or screenshot. Keep the original; save edits as new versions. List what a generator is likely to move or alter: sculptures, signage, screens, vehicles, reflections, empty interiors, stairs, dense crowds.
2. **Fit the generation container** when the source format differs from the model's canvas. Nothing is stretched or cropped; missing area becomes black bars (`scripts/media/containerize.py`).
3. **Write a versioned shot brief and prompt.** New version, new file.
4. **Dry-run and preflight.** Validate records, recompute the estimate, check provider limits, show the approval block.

## Approve and generate
5. **A human approves one generation attempt.**
6. **Submit one paid request.** No automatic retry, no silent change of provider, model or resolution.

## Finish and account
7. **Standardize a delivery copy** separately from the raw result, which is never modified.
8. **Review against the brief:** screening first, then a full-motion human viewing.
9. **Record the run**, including failures and unknown charges.
10. **Report and stop.** Another attempt needs another approval.

## Fitting an unusual format

**Synthetic, illustrative dimensions** (not taken from any project): two non-standard display formats fitted into a 3840×2160 generation canvas.

| Source | Picture inside the canvas | Bars | Share of generated pixels that are picture |
|---|---|---|---|
| 2800×900 (ultra-wide) | 3840×1234 | 463 px top and bottom | about 57 % |
| 1100×900 (narrow) | 2640×2160 | 600 px left and right | about 69 % |

The method is: source proportion, fit, pad, generation canvas, reversible display crop. It has a real cost with fixed-ratio video models: the further the display format is from the canvas, the more of the generated picture is black. Models may also paint into bars, so delivery copies force them to black and screening checks them. To return to the display format, remove the bars and scale down:

```bash
python -m scripts.media.containerize 2800 900
```

The printed `screen_filter` is the ffmpeg filter that does it. It trims a pixel or two rather than stretching.
