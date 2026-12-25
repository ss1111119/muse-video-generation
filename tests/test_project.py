"""Regression checks for the publication and script failure guards."""

import runpy
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from check_project import ROOT, check_links, read_public_files


class ProjectChecks(unittest.TestCase):
    def test_private_file_and_tokens_are_reported_without_echoing_values(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            notes = root / "notes.md"
            fake_token = "gh" + "p_" + "X" * 36
            fake_address = "example-user" + "@" + "example.invalid"
            fake_path = "/".join(("C:", "Users", "example-user", "clip.mp4"))
            notes.write_text(
                "\n".join((fake_token, fake_address, fake_path)), encoding="utf-8"
            )
            media = root / "unpublished.mp4"
            media.write_bytes(b"fixture")
            _, errors = read_public_files(root, [notes, media])
        self.assertEqual(len(errors), 4)
        report = "\n".join(errors)
        for value in (fake_token, fake_address, fake_path, media.name):
            self.assertNotIn(value, report)

    def test_valid_heading_and_missing_local_links(self):
        root = ROOT / "docs"
        documents = {
            root / "index.md": (
                "[valid](guide.md#example-heading)\n"
                "[missing](guide.md#wrong)\n"
                "[outside](../README.md)\n"
                "[also missing][reference]\n\n[reference]: missing.md\n"
            ),
            root / "guide.md": "# Example heading\n",
        }
        errors, external = check_links(root, documents)
        self.assertEqual(len(errors), 3)
        self.assertFalse(external)

    def test_seam_verdict_boundaries(self):
        classify = runpy.run_path(
            str(ROOT / "video-generation" / "bin" / "seam_check.py")
        )["classify"]
        for seam, baseline, verdict in (
            (25.0, 28.0, "continuous"), (24.9, 28.0, "uncertain"),
            (16.0, 28.0, "new-shot"), (14.0, 15.0, "uncertain"),
            (99.0, 99.0, "uncertain"), (30.0, None, "uncertain"),
        ):
            with self.subTest(seam=seam, baseline=baseline):
                self.assertEqual(classify(seam, baseline), verdict)

    def test_failed_ffmpeg_cannot_be_reported_as_non_silence(self):
        audio_qc = runpy.run_path(
            str(ROOT / "video-generation" / "bin" / "audio_qc.py")
        )
        failed = subprocess.CalledProcessError(1, ["ffmpeg"], stderr="synthetic failure")
        with patch("subprocess.run", side_effect=failed):
            with self.assertRaisesRegex(SystemExit, "ffmpeg failed"):
                audio_qc["silence_intervals"]("synthetic.mp4", -35, 0.3)
