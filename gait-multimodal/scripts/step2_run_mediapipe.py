"""Run MediaPipe over Toronto videos and cache landmarks to parquet.

MediaPipe is slow (~10 fps), so results are cached under data/interim/mediapipe/
and reused by the analysis scripts.

Usage:
  PYTHONPATH=src python scripts/step2_run_mediapipe.py OAW01 bottom
  PYTHONPATH=src python scripts/step2_run_mediapipe.py --all
"""
from __future__ import annotations
import sys, time, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
from gait.pose.mediapipe_pose import run_video

VID = Path("data/external/toronto-older-adults-gait/Videos")
OUT = Path("data/interim/mediapipe")


def process(subject: str, view: str = "bottom", force: bool = False):
    src = VID / f"{subject}-{view}.mp4"
    if not src.exists():
        print(f"  missing {src}")
        return None
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / f"{subject}-{view}.parquet"
    if dst.exists() and not force:
        print(f"  cached: {dst.name}")
        return dst
    t0 = time.time()
    df, meta = run_video(src, world=True)
    df.attrs.update(meta)
    df.to_parquet(dst)
    el = time.time() - t0
    print(f"  {subject}-{view}: {meta['processed']} frames, "
          f"detection {meta['detection_rate']:.0%}, {el:.0f}s ({meta['processed']/el:.1f} fps) -> {dst.name}")
    return dst


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--all":
        subs = sorted({p.stem.rsplit("-", 1)[0] for p in VID.glob("*.mp4")})
        for s in subs:
            process(s, "bottom")
    else:
        subject = args[0] if args else "OAW01"
        view = args[1] if len(args) > 1 else "bottom"
        process(subject, view)
