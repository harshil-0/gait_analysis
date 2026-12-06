"""Extract only what milestone 6 needs from a Kuopio archive.

Per subject: imu_extracted/*.mat, openpose/** (JSON keypoints) and mocap/*.c3d
(skipping the calibration trials and the multi-GB raw Vicon files). Subjects 11,
14, 37 and 49 have no IMU/keypoints and are skipped.

Run:  PYTHONPATH=src python scripts/m6_extract_kuopio.py [archive.zip]
"""
from __future__ import annotations
import sys, zipfile
from pathlib import Path

ROOT = Path("data/external/kuopio-gait")
NO_DATA = {11, 14, 37, 49}


def wanted(name: str) -> bool:
    p = name.split("/")
    if len(p) < 3 or int(p[0]) in NO_DATA:
        return False
    if p[1] == "imu_extracted":
        return name.endswith(".mat")
    if p[1] == "openpose":
        return name.endswith(".json")
    if p[1] == "mocap":
        return name.endswith(".c3d") and not p[-1].startswith(("calib_", "mass"))
    return False


def main(archive):
    out = ROOT / "extracted"
    out.mkdir(exist_ok=True)
    zf = zipfile.ZipFile(archive)
    todo = [i for i in zf.infolist() if not i.is_dir() and wanted(i.filename)]
    print(f"extracting {len(todo)} files ({sum(i.file_size for i in todo)/1e9:.2f} GB) -> {out}")
    for k, info in enumerate(todo, 1):
        dest = out / info.filename
        if dest.exists() and dest.stat().st_size == info.file_size:
            continue
        zf.extract(info, out)
        if k % 10000 == 0:
            print(f"  {k}/{len(todo)}", flush=True)
    print("done")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "measurement_data_1_to_17.zip"))
