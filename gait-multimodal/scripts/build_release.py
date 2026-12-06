"""Build or verify the GitHub handoff archive without modifying source files."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_ROOT = "gait-multimodal-release"
RELEASE_REVISION = "v1.0.1"
MANIFEST = "RELEASE_MANIFEST.json"
ROOT_FILES = (
    ".gitattributes", ".gitignore", "README.md", "PROJECT_STATUS.md", "Gait_Analysis_Project_Plan.md",
    "Milestone3_Report.md", "milestone3_coding_brief.md", "Milestone4_Plan.md",
    "Milestone9_Plan.md", "milestones.html", "LIVE_DEMO.md", "REPRODUCIBILITY.md", "THIRD_PARTY_NOTICES.md",
)
PACKAGE_FILES = (
    ".gitignore", "README.md", "pyproject.toml", "requirements.txt", "requirements-demo.txt", "requirements-test.txt",
    "data/README.md", "data/DATASETS.md",
)
SOURCE_DIRS = ("apps", "configs", "scripts", "src", "tests")
SOURCE_EXTENSIONS = {".py", ".yaml", ".yml", ".sh", ".toml"}
REPORT_EXTENSIONS = (".md", ".docx", ".pdf")
EVIDENCE_EXTENSIONS = (".csv", ".csv.gz", ".json")
FIGURE_EXTENSIONS = {".png", ".svg"}
FINAL_REPORT = "Final_Gait_Multimodal_Report"
REPORTS = "gait-multimodal/reports"
RESEARCH_MODEL = "m8_research_models.joblib"
EXAMPLE_REPORT = "m11_example_participant.html"
# Per-person clinical descriptors stay in the research workspace.
EXCLUDED_EVIDENCE = {"m7_participant_metadata.csv"}
EVIDENCE_NAME = re.compile(r"^(m\d+_|step\d+_)")
INVALID_PATH_CHAR = re.compile(r'[\\<>:"|?*\x00-\x1f]')
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
REQUIRED_FILES = {
    *ROOT_FILES,
    *(f"gait-multimodal/{name}" for name in PACKAGE_FILES),
    *(f"{REPORTS}/{FINAL_REPORT}{ext}" for ext in REPORT_EXTENSIONS),
    *(f"{REPORTS}/{name}" for name in (
        RESEARCH_MODEL, EXAMPLE_REPORT, "REPORT_INDEX.md", "Milestone11_Adversarial_Audit.md",
        "m8_run.json", "m7_cohort_curves.csv", "m8_model_comparison_metrics.csv",
        "m9_conditional_ablation.csv", "m9_strict_admission.json",
        "figures/m7_joint_curves.png", "figures/m8_model_comparison.png",
        "figures/m9_conditional_ablation.png",
    )),
    "gait-multimodal/apps/dashboard/app.py", "gait-multimodal/src/gait/demo.py",
    "gait-multimodal/scripts/run_pipeline.py", "gait-multimodal/scripts/build_release.py",
}


def report_scope(path: PurePosixPath) -> str | None:
    """Classify allowed report and evidence paths relative to the reports directory."""
    if path.parts[0] == "m4_pilot":
        path = path.relative_to("m4_pilot")
    elif path.parent == PurePosixPath("."):
        if path.name == RESEARCH_MODEL:
            return "research model"
        if path.name == EXAMPLE_REPORT:
            return "synthetic demonstration report"
    name = path.name
    if path.parent == PurePosixPath("figures") and path.suffix in FIGURE_EXTENSIONS and EVIDENCE_NAME.match(name):
        return "study figure"
    if path.parent != PurePosixPath(".") or name.casefold() in EXCLUDED_EVIDENCE:
        return None
    if name.endswith(REPORT_EXTENSIONS) and name.startswith(("Milestone", "Final_", "REPORT_", "m4_data_")):
        return "study report"
    if name.endswith(EVIDENCE_EXTENSIONS) and EVIDENCE_NAME.match(name):
        return "synthetic evidence" if name.startswith("m9_synthetic") else "derived study evidence"
    return None


def release_scope(name: str) -> str | None:
    """Return the documented scope for a path in the handoff allowlist."""
    if name in ROOT_FILES:
        return "project documentation"
    if name == "LICENSE":
        return "project license"
    if not name.startswith("gait-multimodal/"):
        return None

    path = PurePosixPath(name).relative_to("gait-multimodal")
    if path.as_posix() in PACKAGE_FILES:
        return "project setup"
    folder, *rest = path.parts
    if folder in SOURCE_DIRS and path.suffix in SOURCE_EXTENSIONS and rest:
        if not any(part.startswith(".") or part == "__pycache__" for part in rest):
            return "software and tests"
    if folder == "data" and len(rest) == 2:
        if rest[0] in {"raw", "external", "processed", "interim"} and rest[1] in {".gitignore", ".gitkeep"}:
            return "dataset directory marker"
    if folder == "reports" and rest and rest != ["m4_pilot"]:
        return report_scope(PurePosixPath(*rest))
    return None


def release_inventory(root: Path) -> dict[str, str]:
    """Use release paths and known report names, never the working tree as a whole."""
    package = root / "gait-multimodal"
    candidates = {root / name for name in REQUIRED_FILES}
    if (root / "LICENSE").is_file():
        candidates.add(root / "LICENSE")
    for folder in ("raw", "external", "processed", "interim"):
        for name in (".gitignore", ".gitkeep"):
            marker = package / "data" / folder / name
            if marker.is_file():
                candidates.add(marker)
    for folder in SOURCE_DIRS:
        candidates.update(path for path in (package / folder).rglob("*") if path.is_file())
    for report_dir in (package / "reports", package / "reports" / "m4_pilot"):
        candidates.update(path for path in report_dir.glob("*") if path.is_file())
        candidates.update(path for path in (report_dir / "figures").glob("*") if path.is_file())

    result = {}
    for path in candidates:
        name = path.relative_to(root).as_posix()
        scope = release_scope(name)
        if scope and path.is_file():
            result[name] = scope
    missing = sorted(REQUIRED_FILES - result.keys())
    if missing:
        raise FileNotFoundError("Missing release files:\n" + "\n".join(missing))
    return dict(sorted(result.items()))


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def write_entry(archive: ZipFile, name: str, content: bytes) -> None:
    info = ZipInfo(f"{ARCHIVE_ROOT}/{name}", date_time=ZIP_DATE)
    info.create_system = 3
    info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
    archive.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=6)


def build(root: Path, output: Path) -> int:
    inventory = release_inventory(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".zip", delete=False) as file:
        staging = Path(file.name)
    try:
        manifest = []
        with ZipFile(staging, "w") as archive:
            for name, scope in inventory.items():
                source = root / name
                if source.is_symlink() or not source.resolve().is_relative_to(root.resolve()):
                    raise ValueError(f"Invalid release source: {name}")
                content = source.read_bytes()
                write_entry(archive, name, content)
                manifest.append({"path": name, "scope": scope, "bytes": len(content), "sha256": digest(content)})
            metadata = {"revision": RELEASE_REVISION, "files": manifest}
            write_entry(archive, MANIFEST, (json.dumps(metadata, indent=2) + "\n").encode("utf-8"))
        files = verify(staging)
        staging.replace(output)
        return files
    finally:
        staging.unlink(missing_ok=True)


def verify(path: Path) -> int:
    """Check archive paths, inventory and checksums without extracting files."""
    with ZipFile(path) as archive:
        prefix = ARCHIVE_ROOT + "/"
        infos = archive.infolist()
        names = {info.filename for info in infos}
        if len(infos) != len({name.casefold() for name in names}):
            raise ValueError("Archive contains duplicate paths")
        for info in infos:
            name = info.filename
            parts = name.split("/")
            if (
                not name.startswith(prefix)
                or any(not part or part.endswith((".", " ")) or INVALID_PATH_CHAR.search(part) for part in parts)
                or any(PureWindowsPath(part).is_reserved() for part in parts)
                or (info.create_system == 3 and not stat.S_ISREG(info.external_attr >> 16))
            ):
                raise ValueError(f"Invalid archive member: {name}")
        manifest_path = prefix + MANIFEST
        if manifest_path not in names:
            raise ValueError(f"Archive is missing {MANIFEST}")
        metadata = json.loads(archive.read(manifest_path))
        if metadata.get("revision") != RELEASE_REVISION:
            raise ValueError(f"Expected release revision {RELEASE_REVISION}")
        rows = metadata["files"]
        indexed = {row["path"]: row for row in rows}
        if len(rows) != len(indexed) or {prefix + name for name in indexed} | {manifest_path} != names:
            raise ValueError("Archive membership does not match the manifest")
        missing = sorted(REQUIRED_FILES - indexed.keys())
        if missing:
            raise ValueError("Missing release files:\n" + "\n".join(missing))
        for name, row in indexed.items():
            if not (scope := release_scope(name)) or scope != row["scope"]:
                raise ValueError(f"Unexpected archive member or scope: {name}")
            content = archive.read(prefix + name)
            if len(content) != row["bytes"] or digest(content) != row["sha256"]:
                raise ValueError(f"Checksum mismatch: {name}")
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--output", type=Path, default=ROOT / "release" / "gait-multimodal-github.zip")
    mode.add_argument("--verify", type=Path, metavar="ZIP")
    args = parser.parse_args()
    if args.verify:
        print(f"Verified {verify(args.verify)} files in {args.verify}")
    else:
        files = build(ROOT, args.output)
        mib = args.output.stat().st_size / 1024**2
        print(f"Packaged and verified {files} files ({mib:.1f} MiB) in {args.output}")


if __name__ == "__main__":
    main()
