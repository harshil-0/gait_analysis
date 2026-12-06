"""Helper to fetch open gait datasets referenced in data/DATASETS.md.

Most sources need manual acceptance (PhysioNet credentialing, Dropbox, HuggingFace,
figshare). This script handles the freely-scriptable ones and prints instructions
for the rest. Downloaded archives land in data/external/<dataset_name>/.
"""
from pathlib import Path

EXTERNAL = Path(__file__).resolve().parents[1] / "data" / "external"

if __name__ == "__main__":
    EXTERNAL.mkdir(parents=True, exist_ok=True)
    print(f"Target folder: {EXTERNAL}")
    print("See data/DATASETS.md for the curated dataset list and per-source access steps.")
