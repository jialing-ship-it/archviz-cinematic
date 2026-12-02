#!/usr/bin/env python3
"""Analysis-only comparison of a clip with its source image. It never writes or alters a clip.

  python -m scripts.qc.source_fidelity clip.mp4 source.png [--bar-height 566] [--out report.json]

Two separate questions, because a clip can be perfectly steady and still have redrawn the building:
  A. Source to first and last frame: was the supplied picture preserved, or regenerated and sharpened?
  B. Inside the clip: how did the camera move over every frame, how far do the edges travel, and does motion run out and back?
A similarity transform fitted on matched features is used only to measure camera movement. It is never applied to output.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from scripts.records.common import ROOT, load


def frames_of(path):
    cap = cv2.VideoCapture(str(path))
    out = []
    while True:
        ok, f = cap.read()
        if not ok:
            return out
        out.append(f)


def _gray(x):
    return cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)


def compare(source, frame, cfg):
    a, b = _gray(source).astype(np.float32), _gray(frame).astype(np.float32)
    diff = float(np.abs(a - b).mean())
    sharp = float(cv2.Laplacian(_gray(frame), cv2.CV_64F).var() / max(cv2.Laplacian(_gray(source), cv2.CV_64F).var(), 1e-6))
    return {"mean_abs_diff": round(diff, 2), "sharpness_ratio": round(sharp, 2), "differs_from_source": diff > cfg["redrawn_first_frame_mean_abs_diff"],
            "oversharpened": sharp > cfg["oversharpen_ratio"]}


class Camera:
    def __init__(self, reference):
        self.orb = cv2.ORB_create(3000)
        self.kp, self.des = self.orb.detectAndCompute(_gray(reference), None)
        self.h, self.w = reference.shape[:2]

    def fit(self, frame):
        kp, des = self.orb.detectAndCompute(_gray(frame), None)
        if des is None or self.des is None or len(kp) < 20:
            return None
        matches = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(self.des, des), key=lambda m: m.distance)[:800]
        a = np.float32([self.kp[m.queryIdx].pt for m in matches])
        b = np.float32([kp[m.trainIdx].pt for m in matches])
        matrix, _ = cv2.estimateAffinePartial2D(a, b, ransacReprojThreshold=3)
        if matrix is None:
            return None
        corners = np.float32([[0, 0], [self.w, 0], [0, self.h], [self.w, self.h]])
        travel = np.linalg.norm(corners @ matrix[:, :2].T + matrix[:, 2] - corners, axis=1)
        return {"scale": float(np.hypot(matrix[0, 0], matrix[1, 0])), "corner_travel_px": float(travel.max())}


def out_and_back(frames):
    """Does the second half of the clip undo the first? Dense flow first->middle compared with middle->last."""
    small = [_gray(cv2.resize(f, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)) for f in (frames[0], frames[len(frames) // 2], frames[-1])]
    flow = [cv2.calcOpticalFlowFarneback(small[i], small[i + 1], None, 0.5, 4, 21, 3, 5, 1.1, 0) for i in (0, 1)]
    moving = (np.linalg.norm(flow[0], axis=2) > 0.5) | (np.linalg.norm(flow[1], axis=2) > 0.5)
    if moving.sum() < 50:
        return {"flow_correlation": None, "reverse_motion_flag": False}
    cc = float(np.corrcoef(flow[0][moving].ravel(), flow[1][moving].ravel())[0, 1])
    return {"flow_correlation": round(cc, 2), "reverse_motion_flag": cc < -0.3}


def analyse(clip, source_image, bar_height=0, config=None):
    cfg = (config or load(ROOT / "configs" / "qc.example.yaml"))["source_fidelity"]
    source, frames = cv2.imread(str(source_image)), frames_of(clip)
    if source is None or not frames:
        raise ValueError("cannot read the source image or the clip")
    h = source.shape[0]
    crop = lambda x: x[bar_height:h - bar_height]
    source, frames = crop(source), [crop(f) for f in frames]
    camera = Camera(frames[0])
    path = [camera.fit(f) for f in frames]
    fitted = [(i, p) for i, p in enumerate(path) if p]
    motion = {"frames": len(frames), "frames_fitted": len(fitted)}
    if fitted:
        worst = max(fitted, key=lambda x: abs(x[1]["scale"] - 1))
        motion.update(max_scale_change_pct=round((worst[1]["scale"] - 1) * 100, 2), max_scale_change_frame=worst[0],
                      end_scale_change_pct=round((fitted[-1][1]["scale"] - 1) * 100, 2),
                      max_corner_travel_px=round(max(p["corner_travel_px"] for _, p in fitted), 1))
    return {"clip": Path(clip).name, "source": Path(source_image).name,
            "source_to_first_frame": compare(source, frames[0], cfg), "source_to_last_frame": compare(source, frames[-1], cfg),
            "camera_over_all_frames": motion, "out_and_back": out_and_back(frames),
            "note": "If the first frame differs from the source, source fidelity is not met, however stable the clip is. A human decides."}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("source")
    ap.add_argument("--bar-height", type=int, default=0)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    report = analyse(a.clip, a.source, a.bar_height)
    print(json.dumps(report, indent=2))
    if a.out:
        if Path(a.out).exists():
            print("STOP report exists; not overwriting")
            return 1
        Path(a.out).write_text(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
