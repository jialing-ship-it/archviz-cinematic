"""File facts from ffprobe (frames are counted by decoding, not read from the header)."""
import json
import subprocess
from pathlib import Path


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,codec_name,profile,width,height,r_frame_rate,nb_read_frames,pix_fmt",
                        "-show_entries", "format=duration,size", "-of", "json", str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {Path(path).name}: file missing or unreadable")
    d = json.loads(r.stdout)
    video = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    if video is None:
        raise RuntimeError(f"{Path(path).name} has no video stream")
    num, den = (video.get("r_frame_rate") or "0/1").split("/")
    return {"codec": video.get("codec_name"), "profile": video.get("profile"), "width": video["width"], "height": video["height"],
            "fps": round(int(num) / max(int(den), 1), 3), "frames": int(video.get("nb_read_frames") or 0),
            "duration_s": round(float(d["format"].get("duration") or 0), 3), "pix_fmt": video.get("pix_fmt"),
            "audio_tracks": sum(s.get("codec_type") == "audio" for s in d["streams"]), "bytes": int(d["format"].get("size") or 0)}
