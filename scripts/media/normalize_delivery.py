#!/usr/bin/env python3
"""Standardize a raw generated clip into a delivery file, leaving the raw file untouched.

  python -m scripts.media.normalize_delivery raw.mp4 delivery.mp4 [--bar-height 566] [--frames 120]

Delivery: H.264 yuv420p, 24 fps, exact frame count, no audio. Refusals instead of guesses: an unexpected resolution is not
silently rescaled, a short clip is not padded, an existing file is not overwritten. Standardization only: no stabilization,
sharpening or interpolation. A sidecar JSON records both probes and the raw file's hash.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from scripts.qc.probe import probe


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize(raw, out, frames=120, fps=24, size=(3840, 2160), bar_height=None, crf=14):
    raw, out = Path(raw), Path(out)
    sidecar = out.with_name(out.name + ".normalize.json")
    for p in (out, sidecar):
        if p.exists():
            raise FileExistsError(f"{p.name} exists; not overwriting")
    before, rp = sha256_file(raw), probe(raw)
    if (rp["width"], rp["height"]) != tuple(size):
        raise ValueError(f"raw is {rp['width']}x{rp['height']}, expected {size[0]}x{size[1]}: not rescaled silently")
    resampled = abs(rp["fps"] - fps) > 0.01
    available = int(rp["frames"] * fps / rp["fps"]) if resampled else rp["frames"]
    if available < frames:
        raise ValueError(f"only about {available} frames at {fps} fps are available, {frames} requested: not padded")
    cmd = ["ffmpeg", "-v", "error", "-n", "-i", str(raw), "-map", "0:v:0", "-r", str(fps), "-frames:v", str(frames)]
    if bar_height:
        cmd += ["-vf", f"drawbox=x=0:y=0:w=iw:h={bar_height}:color=black:t=fill,drawbox=x=0:y=ih-{bar_height}:w=iw:h={bar_height}:color=black:t=fill"]
    cmd += ["-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    if sha256_file(raw) != before:
        raise RuntimeError("the raw file changed; it must never")
    op = probe(out)
    if (op["frames"], op["audio_tracks"]) != (frames, 0) or abs(op["fps"] - fps) > 0.01:
        raise RuntimeError(f"delivery check failed: {op}")
    meta = {"raw_file": raw.name, "raw_sha256": before, "raw_probe": rp, "delivery_file": out.name, "delivery_probe": op,
            "audio_removed": rp["audio_tracks"] > 0, "fps_resampled": resampled, "bars_forced_black_px": bar_height}
    sidecar.write_text(json.dumps(meta, indent=2) + "\n")
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw")
    ap.add_argument("out")
    ap.add_argument("--frames", type=int, default=120)
    ap.add_argument("--bar-height", type=int)
    a = ap.parse_args(argv)
    try:
        m = normalize(a.raw, a.out, a.frames, bar_height=a.bar_height)
    except (FileExistsError, ValueError, RuntimeError) as e:
        print(f"STOP {e}")
        return 1
    print(json.dumps(m["delivery_probe"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
