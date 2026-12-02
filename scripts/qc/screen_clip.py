#!/usr/bin/env python3
"""Technical screening of a clip. Free and local.

  python -m scripts.qc.screen_clip clip.mp4 [--config configs/qc.example.yaml] [--people] [--out report.json]

Technical screening can flag anomalies, but it does not replace full-motion human review. This tool never returns an
'accept': it reports pass / flag / fail on measurable properties and always asks for a human to watch the clip.
Camera numbers come from phase correlation against an early frame; moving subjects also move them, so read a high value
as a reason to look, not as a verdict.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from scripts.qc.probe import probe
from scripts.records.common import ROOT, load

ANALYSIS_WIDTH = 1920


def read_gray(path, w, h):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w)


def black_rows(frames, level):
    """Rows at the top and bottom that stay black in every frame."""
    peak = frames.max(axis=(0, 2))
    top = 0
    while top < len(peak) and peak[top] <= level:
        top += 1
    bottom = 0
    while bottom < len(peak) - top and peak[len(peak) - 1 - bottom] <= level:
        bottom += 1
    return top, bottom


def camera_drift(frames, to_pixels):
    f = frames.astype(np.float32)
    h, w = f.shape[1:]

    def shifts(ys, xs):
        ref = f[0][ys, xs]
        window = cv2.createHanningWindow((ref.shape[1], ref.shape[0]), cv2.CV_32F)
        return [float(np.hypot(*cv2.phaseCorrelate(ref, x[ys, xs], window)[0])) * to_pixels for x in f[1:]]

    whole = shifts(slice(0, h), slice(0, w))
    top, bottom, left, right = slice(0, h // 2), slice(h // 2, h), slice(0, w // 2), slice(w // 2, w)
    quadrants = {n: round(max(shifts(ys, xs)), 2) for n, ys, xs in
                 (("top-left", top, left), ("top-right", top, right), ("bottom-left", bottom, left), ("bottom-right", bottom, right))}
    return {"max_px": round(max(whole), 2), "mean_px": round(float(np.mean(whole)), 2), "quadrant_max_px": quadrants}


def flicker(frames):
    mean = frames.reshape(len(frames), -1).mean(axis=1)
    k = min(9, len(mean) | 1)
    trend = np.convolve(np.pad(mean, (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid")
    jumps = np.abs(np.diff(mean))
    return {"residual_rms": round(float(np.sqrt(((mean - trend) ** 2).mean())), 3), "max_jump": round(float(jumps.max()) if len(jumps) else 0.0, 3),
            "mean_luma_first": round(float(mean[0]), 2), "mean_luma_last": round(float(mean[-1]), 2)}


def screen(video, config=None, people=True):
    cfg = config or load(ROOT / "configs" / "qc.example.yaml")
    want, meta = cfg["delivery"], probe(video)
    checks = []

    def add(name, status, detail):
        checks.append({"check": name, "status": status, "detail": detail})

    frames_expected = int(round(want["duration_seconds"] * want["fps"]))
    add("resolution", "pass" if (meta["width"], meta["height"]) == (want["width"], want["height"]) else "fail",
        f"{meta['width']}x{meta['height']} (brief: {want['width']}x{want['height']})")
    add("frame_rate", "pass" if abs(meta["fps"] - want["fps"]) < 0.01 else "fail", f"{meta['fps']} fps")
    add("frame_count", "pass" if meta["frames"] == frames_expected else "fail", f"{meta['frames']} decoded, {frames_expected} expected")
    add("duration", "pass" if abs(meta["duration_s"] - want["duration_seconds"]) < 0.05 else "fail", f"{meta['duration_s']} s")
    add("codec", "pass" if meta["codec"] == want["codec"] else "flag", f"{meta['codec']} {meta['pix_fmt']}")
    audio_ok = (meta["audio_tracks"] > 0) == want["audio"]
    add("audio", "pass" if audio_ok else "fail", f"{meta['audio_tracks']} audio track(s)")

    aw = min(ANALYSIS_WIDTH, meta["width"])
    ah = int(round(meta["height"] * aw / meta["width"] / 2)) * 2
    scale = meta["width"] / aw
    frames = read_gray(video, aw, ah)
    top, bottom = black_rows(frames, cfg["bars"]["max_black_level"])
    expected = cfg["bars"].get("expected_height_px")
    if expected:
        ok = top * scale >= expected - 2 * scale and bottom * scale >= expected - 2 * scale
        add("letterbox_bars", "pass" if ok else "fail", f"black in every frame: top {top * scale:.0f} px, bottom {bottom * scale:.0f} px, expected {expected}")
    active = frames[:, top:ah - bottom, :]
    cam = cfg["camera"]
    skip = cam["skip_leading_frames"] if len(active) >= 30 else 0
    active = active[skip:]
    if len(active) > 1:
        d = camera_drift(active, scale)
        status = "pass" if d["max_px"] <= cam["drift_pass_px"] else "flag" if d["max_px"] <= cam["drift_warn_px"] else "fail"
        add("camera_drift", status, f"max {d['max_px']} px, mean {d['mean_px']} px against frame {skip}")
        worst = max(d["quadrant_max_px"].values())
        add("regional_displacement", "pass" if worst <= cam["drift_pass_px"] * 2 else "flag", f"largest by quadrant: {d['quadrant_max_px']} px")
        fl = flicker(active)
        calm = fl["residual_rms"] <= cfg["flicker"]["residual_rms_warn"] and fl["max_jump"] <= cfg["flicker"]["max_jump_warn"]
        add("flicker", "pass" if calm else "flag", f"residual RMS {fl['residual_rms']}, largest jump {fl['max_jump']}, mean luma {fl['mean_luma_first']} -> {fl['mean_luma_last']}")
        sharp = [float(cv2.Laplacian(f, cv2.CV_64F).var()) for f in (active[0], active[-1])]
        ratio = sharp[1] / sharp[0] if sharp[0] else 1.0
        add("texture", "pass" if ratio >= cfg["texture"]["min_sharpness_ratio"] else "flag", f"sharpness ratio last/first {ratio:.2f}")
    states = {c["status"] for c in checks}
    return {"file": Path(video).name, "media": meta, "checks": checks,
            "technical_status": "fail" if "fail" in states else "flag" if "flag" in states else "pass",
            "human_review_required": True,
            "review_focus": ["architectural integrity", "semantic correctness", "camera behaviour", "temporal continuity"]
                            + (["human motion", "faces and limbs"] if people else []),
            "note": "Technical screening can flag anomalies, but it does not replace full-motion human review."}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--config", default=str(ROOT / "configs" / "qc.example.yaml"))
    ap.add_argument("--people", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    report = screen(a.video, load(a.config), a.people)
    for c in report["checks"]:
        print(f"{c['status']:5} {c['check']}: {c['detail']}")
    print(f"technical status: {report['technical_status']}; human full-motion review required")
    if a.out:
        if Path(a.out).exists():
            print("STOP report exists; not overwriting")
            return 1
        Path(a.out).write_text(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
