#!/usr/bin/env python3
"""Fit a source render into a fixed generation canvas without stretching or cropping it, and invert that fit for delivery.

  python -m scripts.media.containerize 2800 900                       # synthetic example: print both ffmpeg filters
  python -m scripts.media.containerize --apply source.png container.png

Wider than the canvas -> black bars top and bottom (letterbox). Narrower -> bars left and right (pillarbox).
The screen filter removes the bars and scales the picture back to the source format, trimming at most a pixel or two
rather than stretching. Free and local.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path


def _even_down(v):
    return int(v) - int(v) % 2


def _even_up(v):
    n = math.ceil(v - 1e-6)
    return n + n % 2


def geometry(src_w, src_h, canvas=(3840, 2160)):
    cw, ch = canvas
    if src_w * ch >= src_h * cw:                       # as wide as the canvas, or wider
        w, h = cw, _even_down(round(src_h * cw / src_w))
    else:
        w, h = _even_down(round(src_w * ch / src_h)), ch
    bx, by = (cw - w) // 2, (ch - h) // 2
    if 2 * bx + w != cw or 2 * by + h != ch:
        raise ValueError("bars would be unequal; adjust the source size")
    fit = "letterbox" if by else "pillarbox" if bx else "exact"
    k = max(src_w / w, src_h / h)
    sw, sh = _even_up(w * k), _even_up(h * k)
    return {"fit": fit, "picture_width": w, "picture_height": h, "bar_x": bx, "bar_y": by,
            "picture_share": round(w * h / (cw * ch), 3),
            "container_filter": f"scale={w}:{h}:flags=lanczos,pad={cw}:{ch}:{bx}:{by}:black",
            "screen_filter": f"crop={w}:{h}:{bx}:{by},scale={sw}:{sh}:flags=lanczos,crop={src_w}:{src_h}"}


def image_size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    return s["width"], s["height"]


def apply(source, out, canvas=(3840, 2160)):
    if Path(out).exists():
        raise FileExistsError(f"{out} exists; not overwriting")
    g = geometry(*image_size(source), canvas)
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-i", str(source), "-vf", g["container_filter"], "-frames:v", "1", str(out)], check=True)
    return g


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("values", nargs=2, help="WIDTH HEIGHT, or with --apply: SOURCE OUT")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    g = apply(*a.values) if a.apply else geometry(int(a.values[0]), int(a.values[1]))
    print(json.dumps(g, indent=2))


if __name__ == "__main__":
    sys.exit(main())
