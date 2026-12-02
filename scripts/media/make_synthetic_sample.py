#!/usr/bin/env python3
"""Draw a synthetic 'architectural render' and short synthetic clips, so the tools can be run with no client material.

  python -m scripts.media.make_synthetic_sample media/            # writes a source, a container and four clips

The scenarios imitate production situations in the examples; they are drawings, not generated video:
  steady      locked camera, gentle foliage motion
  object      locked camera, a decorative object that should be static changes pose
  push_in     the camera pushes in far more than a brief allows
  stairs      riders travel while the stair treads stay still
Screening can measure a push-in. It cannot know that an object was meant to be static or that riders on frozen stairs are
wrong: that is what the human review is for.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from scripts.media.containerize import geometry

SOURCE = (2800, 900)       # synthetic, illustrative ultra-wide format
SCENARIOS = ("steady", "object", "push_in", "stairs")


def source_image(w=SOURCE[0], h=SOURCE[1], seed=3):
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.uint8)
    img[:] = np.linspace((196, 168, 150), (170, 182, 196), h).astype(np.uint8)[:, None, :]
    ground = int(h * 0.78)
    img[ground:] = (128, 132, 138)
    x = int(w * 0.05)
    while x < w * 0.93:
        bw, top = int(rng.integers(w // 14, w // 8)), int(rng.integers(int(h * 0.12), int(h * 0.38)))
        shade = int(rng.integers(120, 190))
        cv2.rectangle(img, (x, top), (x + bw, ground), (shade - 20, shade - 8, shade), -1)
        for wy in range(top + 18, ground - 40, 46):
            for wx in range(x + 14, x + bw - 30, 38):
                cv2.rectangle(img, (wx, wy), (wx + 22, wy + 30), (72, 70, 66) if rng.random() < 0.7 else (120, 185, 235), -1)
        x += bw + int(rng.integers(20, 60))
    for gx in range(0, w, 160):
        cv2.line(img, (gx, ground), (gx - 220, h), (112, 116, 122), 2)
    noise = rng.normal(0, 3, (h, w, 1))
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def container(src, canvas=(3840, 2160)):
    g = geometry(src.shape[1], src.shape[0], canvas)
    out = np.zeros((canvas[1], canvas[0], 3), np.uint8)
    out[g["bar_y"]:g["bar_y"] + g["picture_height"], g["bar_x"]:g["bar_x"] + g["picture_width"]] = cv2.resize(
        src, (g["picture_width"], g["picture_height"]), interpolation=cv2.INTER_LANCZOS4)
    return out, g


def frame(base, g, scenario, t):
    """t runs from 0 to 1."""
    f = base.copy()
    cw, ch = f.shape[1], f.shape[0]
    y0, y1 = g["bar_y"], g["bar_y"] + g["picture_height"]
    u = cw / 3840
    ground = y0 + int((y1 - y0) * 0.78)
    for i in range(6):                                      # foliage: small repeating sway
        cx = int((300 + 620 * i) * u + 5 * u * np.sin(6.283 * (t + i / 6)))
        cv2.circle(f, (cx, ground - int(30 * u)), int(46 * u), (60, 110, 70), -1)
    if scenario == "object":                                # a 'static' sculpture lifts its arm
        px, py, angle = int(1900 * u), ground - int(70 * u), -1.2 + 1.8 * min(t * 2, 1.0)
        cv2.circle(f, (px, py), int(48 * u), (80, 130, 190), -1)
        cv2.line(f, (px, py), (px + int(150 * u * np.cos(angle)), py - int(150 * u * np.sin(angle))), (80, 130, 190), int(26 * u))
    if scenario == "stairs":                                # treads never move, riders do
        for i in range(14):
            sx, sy = int((2500 + 52 * i) * u), ground + int((120 - 24 * i) * u)
            cv2.rectangle(f, (sx, sy), (sx + int(60 * u), sy + int(14 * u)), (60, 60, 64), -1)
        for k in (0.0, 0.45):
            p = (t * 0.6 + k) % 1.0
            cv2.circle(f, (int((2530 + 676 * p) * u), ground + int((70 - 312 * p) * u)), int(22 * u), (40, 40, 160), -1)
    if scenario == "push_in":
        m = cv2.getRotationMatrix2D((cw / 2, ch / 2), 0, 1 + 0.05 * t)
        f = cv2.warpAffine(f, m, (cw, ch), flags=cv2.INTER_LINEAR)
    f[:y0], f[y1:] = 0, 0
    return f


def write_clip(path, base, g, scenario, frames=120, fps=24):
    h, w = base.shape[:2]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
    for i in range(frames):
        p.stdin.write(frame(base, g, scenario, i / max(frames - 1, 1)).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed")


def build(out_dir, canvas=(3840, 2160), scenarios=SCENARIOS, frames=120):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    src = source_image()
    base, g = container(src, canvas)
    cv2.imwrite(str(out / "synthetic_source.png"), src)
    cv2.imwrite(str(out / "synthetic_container.png"), base)
    for s in scenarios:
        write_clip(out / f"synthetic_{s}.mp4", base, g, s, frames)
    return g


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_dir")
    a = ap.parse_args(argv)
    g = build(a.out_dir)
    print(f"written to {a.out_dir} (bars {g['bar_y']} px)")


if __name__ == "__main__":
    sys.exit(main())
