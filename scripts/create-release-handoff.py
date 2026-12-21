#!/usr/bin/env python3
"""Create a clean source/model handoff package from a Git ref."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path


REQUIRED_MODEL_FILES = (
    Path("ml/artifacts/lightgbm_v1.json"),
    Path("ml/artifacts/lightgbm_v1.txt"),
)
MODEL_FILE_NAMES = {path.name for path in REQUIRED_MODEL_FILES}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def archive_members(archive: Path) -> list[str]:
    with tarfile.open(archive, "r:gz") as handle:
        return [member.name for member in handle.getmembers() if member.isfile()]


def packaged_model_members(archive: Path) -> list[str]:
    """Return members that are zip files bundling model artifacts, whatever their name."""
    found = []
    with tarfile.open(archive, "r:gz") as handle:
        for member in handle.getmembers():
            if not member.isfile():
                continue
            data = handle.extractfile(member).read()
            if not zipfile.is_zipfile(io.BytesIO(data)):
                continue
            with zipfile.ZipFile(io.BytesIO(data)) as bundle:
                if any(Path(name).name in MODEL_FILE_NAMES for name in bundle.namelist()):
                    found.append(member.name)
    return found


def package_files(archive: Path) -> dict[str, str]:
    with tempfile.TemporaryDirectory(prefix="fraudshield-handoff-") as temp:
        extracted = Path(temp)
        with tarfile.open(archive, "r:gz") as handle:
            handle.extractall(extracted, filter="data")
        files = {}
        for path in sorted(p for p in extracted.rglob("*") if p.is_file()):
            files[str(path.relative_to(extracted))] = sha256(path)
        return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ref", default="HEAD", help="Git ref to archive (default: HEAD)")
    args = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if output.exists():
        raise SystemExit(f"output already exists: {output}")
    for relative in REQUIRED_MODEL_FILES:
        if not (repo / relative).is_file():
            raise SystemExit(f"missing model artifact: {relative}")

    commit = git(repo, "rev-parse", "--verify", f"{args.ref}^{{commit}}")
    output.mkdir(parents=True)
    source_archive = output / "source.tar.gz"
    model_archive = output / "model.tar.gz"

    with source_archive.open("wb") as stream:
        subprocess.run(
            ["git", "archive", "--format=tar.gz", args.ref],
            cwd=repo,
            stdout=stream,
            check=True,
        )

    with tarfile.open(model_archive, "w:gz") as handle:
        for relative in REQUIRED_MODEL_FILES:
            handle.add(repo / relative, arcname=str(relative))

    source_members = archive_members(source_archive)
    model_members = archive_members(model_archive)
    forbidden = ("/.git/", "/node_modules/", "/dist/", "/outputs/")
    if any(any(token in f"/{name}" for token in forbidden) for name in source_members):
        raise SystemExit("source archive contains a forbidden generated directory")
    if any(
        (name.endswith("/.env") or "/.env." in name) and not name.endswith("/.env.example")
        for name in source_members
    ):
        raise SystemExit("source archive contains a non-example environment file")
    if any(name.startswith("ml/artifacts/") and not name.endswith(".gitkeep") for name in source_members):
        raise SystemExit("source archive unexpectedly contains model artifacts")
    if any(Path(name).name in MODEL_FILE_NAMES for name in source_members):
        raise SystemExit("source archive contains model artifacts outside ml/artifacts/")
    bundled = packaged_model_members(source_archive)
    if bundled:
        raise SystemExit(f"source archive contains packaged model artifacts: {', '.join(bundled)}")

    manifest = {
        "format_version": 2,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_ref": args.ref,
        "source_commit": commit,
        "kind": "working project handoff; verify before tagging a release",
        "archives": {
            "source.tar.gz": {"sha256": sha256(source_archive), "files": package_files(source_archive)},
            "model.tar.gz": {"sha256": sha256(model_archive), "files": package_files(model_archive)},
        },
    }
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sums = "".join(f"{sha256(path)}  {path.name}\n" for path in (source_archive, model_archive, manifest_path))
    (output / "SHA256SUMS").write_text(sums, encoding="utf-8")
    print(f"Created {output}")
    print(f"Source commit: {commit}")
    print(f"Source files: {len(manifest['archives']['source.tar.gz']['files'])}")
    print(f"Model files: {len(manifest['archives']['model.tar.gz']['files'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
