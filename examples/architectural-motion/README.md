# Architectural motion: finish in post

> **Synthetic example.** Modeled on a pattern seen in production work. The source and clips are drawings made by `scripts/media/make_synthetic_sample.py`; IDs, costs and verdicts are illustrative and are not copies of production records. The screening report is the real output of `scripts/qc/screen_clip.py` on the synthetic clip.

The raw clip pushes in about 5 % where the brief allowed about 1 % (`screening-report.json`: fail). A human chooses **post_production**: the opening 33 frames are retimed to five seconds with ffmpeg motion interpolation. The new file is screened again (`screening-report-delivery.json`: flag, about 1.25 % scale change) and still needs human review.

Reproduce after `python -m scripts.media.make_synthetic_sample media/`:

```bash
ffmpeg -i media/synthetic_push_in.mp4 -vf "trim=end_frame=33,setpts=PTS*4,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc" -frames:v 120 -c:v libx264 -crf 16 -pix_fmt yuv420p -an media/synthetic_push_in_retimed.mp4
```

Lesson: post-production can be a production strategy, not merely a rescue step.
