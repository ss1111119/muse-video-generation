"""Build and verify the standalone Muse installation ZIP."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import yaml

from check_project import ROOT, check_links, check_skill, read_public_files

SKILL_PATHS = (
    ".gitignore",
    "CHANGELOG.md",
    "LICENSE",
    "README.md",
    "SKILL.md",
    "SOURCES.md",
    "skill.yaml",
    "bin/audio_qc.py",
    "bin/compare_sheet.py",
    "bin/extract_frames.py",
    "bin/formosan_voice.py",
    "bin/seam_check.py",
    "references/anti-distortion.md",
    "references/characters.example.md",
    "references/cinematic.md",
    "references/dialogue-audio.md",
    "references/formosan-language.md",
    "references/phone-selfie.md",
    "references/prompt-template.md",
    "references/qc-acceptance.md",
    "references/repair-workflow.md",
    "references/stitch-workflow.md",
    "references/transitions.md",
)


def verify(archive_path, expected):
    with ZipFile(archive_path) as archive, TemporaryDirectory() as directory:
        if sorted(archive.namelist()) != sorted(expected) or archive.testzip() is not None:
            raise SystemExit("ZIP entries or CRC verification failed")
        # Exact name validation above also excludes traversal paths and duplicates.
        archive.extractall(directory)
        root = Path(directory).resolve()
        files = [root / name for name in expected]
        for name, data in expected.items():
            if (root / name).read_bytes() != data:
                raise SystemExit("Extracted file differs from source")
        documents, privacy_errors = read_public_files(root, files)
        link_errors, _ = check_links(root, documents)
        errors = privacy_errors + link_errors + check_skill(root, documents)
        if errors:
            raise SystemExit("\n".join(errors))


def main():
    skill = ROOT / "video-generation"
    files = [skill / name for name in SKILL_PATHS]
    documents, errors = read_public_files(ROOT, files)
    if errors:
        raise SystemExit("\n".join(errors))
    version = yaml.safe_load(documents[skill / "skill.yaml"])["version"]
    errors = check_skill(ROOT, documents)
    if errors:
        raise SystemExit("\n".join(errors))

    name = f"muse-video-generation-v{version}.zip"
    expected = {path.relative_to(ROOT).as_posix(): path.read_bytes() for path in files}
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=dist) as directory:
        staged = Path(directory) / name
        with ZipFile(staged, "w") as archive:
            for entry, data in sorted(expected.items()):
                info = ZipInfo(entry)
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        verify(staged, expected)
        digest = hashlib.sha256(staged.read_bytes()).hexdigest()
        checksum = Path(directory) / f"{name}.sha256"
        checksum.write_bytes(f"{digest}  {name}\n".encode("ascii"))
        staged.replace(dist / name)
        checksum.replace(dist / checksum.name)
    print(f"Verified {len(expected)} ZIP entries.")
    print(f"{digest}  {name}")


if __name__ == "__main__":
    main()
