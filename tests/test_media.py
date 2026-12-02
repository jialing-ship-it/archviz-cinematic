import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import cv2

from scripts.media import containerize, make_synthetic_sample as synth, normalize_delivery
from scripts.qc import screen_clip, source_fidelity
from scripts.qc.probe import probe
from scripts.records.common import ROOT, load

CANVAS = (1280, 720)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class Media(unittest.TestCase):
    """Small synthetic clips: nothing here needs a key, a network or client material."""

    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix="archviz_ref_"))
        cls.geometry = synth.build(cls.dir, CANVAS, scenarios=("steady", "object", "push_in", "stairs"), frames=48)
        cfg = load(ROOT / "configs" / "qc.example.yaml")
        cfg["delivery"].update(width=1280, height=720, duration_seconds=2)
        cfg["bars"]["expected_height_px"] = cls.geometry["bar_y"]
        cls.cfg = cfg

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def clip(self, name):
        return self.dir / f"synthetic_{name}.mp4"

    def status(self, report, check):
        return next(c["status"] for c in report["checks"] if c["check"] == check)

    def test_container_geometry_keeps_the_whole_picture(self):
        wide, tall = containerize.geometry(2800, 900), containerize.geometry(1100, 900)          # synthetic formats
        self.assertEqual((wide["fit"], wide["picture_height"], wide["bar_y"], wide["picture_share"]), ("letterbox", 1234, 463, 0.571))
        self.assertEqual((tall["fit"], tall["picture_width"], tall["bar_x"], tall["picture_share"]), ("pillarbox", 2640, 600, 0.688))

    def test_screen_filter_returns_the_exact_source_format(self):
        for w, h in ((2800, 900), (1100, 900)):
            g = containerize.geometry(w, h)
            out = self.dir / f"screen_{w}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=3840x2160:d=1", "-vf", g["screen_filter"],
                            "-frames:v", "1", str(out)], check=True)
            self.assertEqual(containerize.image_size(out), (w, h))

    def test_steady_clip_passes_screening_but_still_requires_a_human(self):
        r = screen_clip.screen(self.clip("steady"), self.cfg, people=True)
        self.assertEqual(r["technical_status"], "pass")
        self.assertTrue(r["human_review_required"])
        self.assertNotIn("decision", r)                      # screening measures; it never decides

    def test_semantic_faults_pass_screening(self):
        for name in ("object", "stairs"):
            self.assertEqual(screen_clip.screen(self.clip(name), self.cfg)["technical_status"], "pass", name)

    def test_push_in_audio_and_wrong_spec_are_caught(self):
        self.assertIn(self.status(screen_clip.screen(self.clip("push_in"), self.cfg), "camera_drift"), ("flag", "fail"))
        noisy = self.dir / "audio.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(self.clip("steady")), "-f", "lavfi", "-i", "sine=f=440:d=2", "-c:v", "copy", "-c:a", "aac",
                        "-shortest", str(noisy)], check=True)
        self.assertEqual(self.status(screen_clip.screen(noisy, self.cfg), "audio"), "fail")
        cfg = load(ROOT / "configs" / "qc.example.yaml")
        self.assertEqual(self.status(screen_clip.screen(self.clip("steady"), cfg), "resolution"), "fail")

    def test_normalizing_removes_audio_and_leaves_the_raw_file_alone(self):
        raw = self.dir / "raw_audio.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(self.clip("steady")), "-f", "lavfi", "-i", "sine=f=330:d=2", "-c:v", "copy", "-c:a", "aac",
                        "-shortest", str(raw)], check=True)
        before = normalize_delivery.sha256_file(raw)
        meta = normalize_delivery.normalize(raw, self.dir / "delivery.mp4", frames=40, size=CANVAS)
        self.assertEqual(normalize_delivery.sha256_file(raw), before)
        self.assertEqual((meta["delivery_probe"]["frames"], meta["delivery_probe"]["audio_tracks"], meta["audio_removed"]), (40, 0, True))
        with self.assertRaises(FileExistsError):
            normalize_delivery.normalize(raw, self.dir / "delivery.mp4", frames=40, size=CANVAS)
        with self.assertRaises(ValueError):
            normalize_delivery.normalize(raw, self.dir / "other.mp4", frames=400, size=CANVAS)

    def test_media_probe_reports_what_was_decoded(self):
        p = probe(self.clip("steady"))
        self.assertEqual((p["width"], p["height"], p["fps"], p["frames"], p["audio_tracks"]), (1280, 720, 24.0, 48, 0))

    def test_source_fidelity_separates_the_first_frame_from_motion(self):
        source, bar = self.dir / "synthetic_container.png", self.geometry["bar_y"]
        push = source_fidelity.analyse(self.clip("push_in"), source, bar)
        self.assertFalse(push["source_to_first_frame"]["differs_from_source"])
        self.assertTrue(push["source_to_last_frame"]["differs_from_source"])
        self.assertAlmostEqual(push["camera_over_all_frames"]["end_scale_change_pct"], 5.0, delta=0.6)
        redrawn = self.dir / "redrawn.png"
        cv2.imwrite(str(redrawn), 255 - cv2.imread(str(source)))
        steady = source_fidelity.analyse(self.clip("steady"), redrawn, bar)
        self.assertTrue(steady["source_to_first_frame"]["differs_from_source"])


if __name__ == "__main__":
    unittest.main()
