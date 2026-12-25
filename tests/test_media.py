"""Exercise the shipped command lines with disposable FFmpeg test patterns."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

BIN = Path(__file__).resolve().parents[1] / "video-generation" / "bin"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures = TemporaryDirectory()
        cls.addClassCleanup(fixtures.cleanup)
        cls.fixtures = Path(fixtures.name)
        cls.ffmpeg(
            "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
            "-af", "volume=enable='lt(t,0.35)+gt(t,1.65)':volume=0",
            "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ac", "2", cls.fixtures / "wide.mp4",
        )
        cls.ffmpeg(
            "-f", "lavfi", "-i", "testsrc2=size=240x320:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=660:sample_rate=44100",
            "-t", "2", "-c:v", "mpeg4", "-c:a", "aac",
            cls.fixtures / "portrait.mp4",
        )
        cls.ffmpeg(
            "-f", "lavfi", "-i", "testsrc2=size=256x144:rate=25",
            "-t", "2", "-c:v", "libx264", "-an", cls.fixtures / "silent.mp4",
        )

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)

    @staticmethod
    def run_tool(*args, cwd=None, check=True):
        return subprocess.run(
            args, cwd=cwd, check=check, capture_output=True,
            encoding="utf-8", errors="replace", timeout=45,
        )

    @classmethod
    def ffmpeg(cls, *args, cwd=None):
        try:
            return cls.run_tool(
                "ffmpeg", "-nostdin", "-n", "-v", "error", *args, cwd=cwd
            ).stdout
        except subprocess.CalledProcessError as error:
            raise AssertionError(error.stderr) from error

    def cli(self, script, *args, check=True):
        try:
            return self.run_tool(
                sys.executable, BIN / script, *args, cwd=self.work, check=check
            )
        except subprocess.CalledProcessError as error:
            raise AssertionError(error.stderr or error.stdout) from error

    def probe(self, path):
        result = self.run_tool(
            "ffprobe", "-v", "error", "-show_streams", "-show_format",
            "-of", "json", path,
        )
        return json.loads(result.stdout)

    def stream_hash(self, path, stream):
        return self.ffmpeg(
            "-i", path, "-map", stream, "-c", "copy",
            "-f", "streamhash", "-hash", "md5", "-",
        )

    def assert_png(self, name):
        self.assertTrue((self.work / name).read_bytes().startswith(PNG_MAGIC))

    def test_extract_frames_across_input_formats(self):
        for name in ("wide.mp4", "portrait.mp4", "silent.mp4"):
            with self.subTest(name=name):
                prefix = f"check {name}%02d"
                self.cli("extract_frames.py", self.fixtures / name, "3", prefix)
                for number in range(1, 4):
                    self.assert_png(f"{prefix}-f{number}.png")

    def test_extract_default_prefix_and_overwrite(self):
        source = self.work / "-clip 01.mp4"
        source.write_bytes((self.fixtures / "wide.mp4").read_bytes())
        marker = self.work / "-clip 01-f3.png"
        marker.write_bytes(b"existing content")
        result = self.cli("extract_frames.py", source.name, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_bytes(), b"existing content")
        self.assertFalse((self.work / "-clip 01-f1.png").exists())
        self.cli("extract_frames.py", source.name, "--force")
        for number in range(1, 5):
            self.assert_png(f"-clip 01-f{number}.png")

    def test_extract_invalid_count_and_input(self):
        source = self.fixtures / "wide.mp4"
        for args in ((source, "0"), (source, "invalid"), ("missing.mp4", "1")):
            with self.subTest(args=args):
                self.assertNotEqual(
                    self.cli("extract_frames.py", *args, check=False).returncode, 0
                )

    def test_force_cannot_overwrite_input_hardlink(self):
        source = self.fixtures / "wide.mp4"
        alias = self.work / "hardlink-f1.png"
        original = hashlib.sha256(source.read_bytes()).digest()
        os.link(source, alias)
        result = self.cli("extract_frames.py", source, "1", "hardlink",
                          "--force", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(hashlib.sha256(source.read_bytes()).digest(), original)

    def test_compare_sheet_layout_crop_and_overwrite(self):
        reference = self.work / "ref image.png"
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=200x300",
                    "-frames:v", "1", reference)
        for name in ("wide.mp4", "portrait.mp4", "silent.mp4"):
            with self.subTest(name=name):
                out = f"sheet {name}.png"
                result = self.cli("compare_sheet.py", reference,
                                  self.fixtures / name, "3", out,
                                  "--height", "120")
                self.assertIn("order: reference,", result.stdout)
                self.assert_png(out)
                height = self.probe(self.work / out)["streams"][0]["height"]
                self.assertEqual(height, 120)
        out = self.work / "cropped.png"
        self.cli("compare_sheet.py", reference, self.fixtures / "wide.mp4",
                 "2", out, "--ref-crop", "100:100:50:50")
        original = out.read_bytes()
        self.assertNotEqual(
            self.cli("compare_sheet.py", reference, self.fixtures / "wide.mp4",
                     "2", out, check=False).returncode, 0)
        self.assertEqual(out.read_bytes(), original)
        for args in (("0",), ("2", "x.png", "--ref-crop", "bad"),
                     ("2", "y.png", "--height", "10")):
            with self.subTest(args=args):
                self.assertNotEqual(
                    self.cli("compare_sheet.py", reference,
                             self.fixtures / "wide.mp4", *args,
                             check=False).returncode, 0)

    def test_extract_frames_range(self):
        source = self.fixtures / "wide.mp4"
        self.cli("extract_frames.py", source, "2", "part", "--range", "1:1.5")
        self.ffmpeg("-ss", "1.125", "-i", source, "-frames:v", "1",
                    self.work / "expected.png")
        self.assertEqual((self.work / "part-f1.png").read_bytes(),
                         (self.work / "expected.png").read_bytes())
        for value in ("1.5:1", "0:9", "nan:1", "1", "a:b"):
            with self.subTest(value=value):
                self.assertNotEqual(
                    self.cli("extract_frames.py", source, "1", "bad",
                             "--range", value, check=False).returncode, 0)
        self.assertNotEqual(
            self.cli("extract_frames.py", source, "--range",
                     check=False).returncode, 0)

    def test_seam_check_verdicts_and_strip(self):
        for name, start in (("first.mp4", "0"), ("second.mp4", "2")):
            self.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
                        "-ss", start, "-t", "2", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", self.work / name)
        self.ffmpeg("-f", "lavfi", "-i", "color=white:size=320x180:rate=24",
                    "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    self.work / "other.mp4")
        for name, verdict in (("second.mp4", "continuous"), ("other.mp4", "new-shot")):
            with self.subTest(name=name):
                result = json.loads(self.cli(
                    "seam_check.py", "first.mp4", name, f"strip {name}.png",
                    "--height", "90", "--json").stdout)
                self.assertEqual(result["verdict"], verdict)
                self.assert_png(f"strip {name}.png")
                stream = self.probe(self.work / f"strip {name}.png")["streams"][0]
                self.assertEqual((stream["width"], stream["height"]),
                                 (6 * 160 + 5 * 4 + 24, 90))

    def test_range_uses_frame_on_display(self):
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=160x90:rate=1",
                    "-t", "3", "-c:v", "libx264", self.work / "slow.mp4")
        self.cli("extract_frames.py", "slow.mp4", "1", "slow", "--range", "1.1:1.2")
        self.ffmpeg("-ss", "1", "-i", self.work / "slow.mp4", "-frames:v", "1",
                    self.work / "expected.png")
        self.assertEqual((self.work / "slow-f1.png").read_bytes(),
                         (self.work / "expected.png").read_bytes())

    def test_seam_and_range_edge_cases(self):
        wide = self.fixtures / "wide.mp4"
        self.ffmpeg("-i", wide, "-f", "lavfi", "-i", "sine=duration=6",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    self.work / "longaudio.mp4")
        self.ffmpeg("-i", wide, "-frames:v", "1", "-an", "-c:v", "libx264",
                    self.work / "one.mp4")
        self.ffmpeg("-display_rotation", "90", "-i", wide, "-c", "copy",
                    self.work / "rotated.mp4")
        def verdict(*clips):
            out = "-".join(Path(c).name for c in clips) + ".png"
            result = json.loads(self.cli("seam_check.py", *clips, out, "--json").stdout)
            self.assert_png(out)
            return result
        plain = verdict(wide, "one.mp4")
        self.assertEqual(verdict("longaudio.mp4", "one.mp4")["seam_psnr_db"],
                         plain["seam_psnr_db"])
        self.assertEqual(verdict("one.mp4", wide)["verdict"], "uncertain")
        verdict("rotated.mp4", "rotated.mp4")
        result = self.cli("seam_check.py", "rotated.mp4", wide, "x.png", check=False)
        self.assertIn("frame sizes differ", result.stderr)
        self.cli("extract_frames.py", "one.mp4", "1", "single", "--range", "0:0.04")
        self.assert_png("single-f1.png")
        self.cli("extract_frames.py", "longaudio.mp4", "3", "long")
        self.assert_png("long-f3.png")
        self.assertNotEqual(self.cli("extract_frames.py", "longaudio.mp4", "3",
                                     "over", "--range", "1:4",
                                     check=False).returncode, 0)
        self.assertFalse(list(self.work.glob("over-*")))
        self.ffmpeg("-i", self.work / "longaudio.mp4", "-c", "copy",
                    self.work / "longaudio.mkv")
        self.assertEqual(verdict("longaudio.mkv", "one.mp4")["seam_psnr_db"],
                         plain["seam_psnr_db"])
        self.assertNotEqual(self.cli("extract_frames.py", "longaudio.mkv", "1",
                                     "late", "--range", "4:5",
                                     check=False).returncode, 0)

    def test_extract_frames_uses_first_video_stream(self):
        self.ffmpeg("-i", self.fixtures / "silent.mp4", "-i",
                    self.fixtures / "wide.mp4", "-map", "0:v", "-map", "1:v",
                    "-c", "copy", self.work / "two.mp4")
        self.cli("extract_frames.py", "two.mp4", "1", "two", "--range", "0:1")
        stream = self.probe(self.work / "two-f1.png")["streams"][0]
        self.assertEqual((stream["width"], stream["height"]), (256, 144))

    def test_seam_check_refuses_bad_input_and_overwrite(self):
        wide = self.fixtures / "wide.mp4"
        out = self.work / "seam.png"
        self.cli("seam_check.py", wide, wide, out)
        original = out.read_bytes()
        self.assertNotEqual(
            self.cli("seam_check.py", wide, wide, out, check=False).returncode, 0)
        self.assertEqual(out.read_bytes(), original)
        for args in ((wide, self.fixtures / "portrait.mp4", "a.png"),
                     (wide, "missing.mp4", "b.png"),
                     (wide, wide, "c.png", "--frames", "0"),
                     (wide, wide, "d.png", "--height", "10")):
            with self.subTest(args=args):
                self.assertNotEqual(
                    self.cli("seam_check.py", *args, check=False).returncode, 0)

    def test_audio_qc_estimates_intervals_and_extracts_frames(self):
        result = self.cli(
            "audio_qc.py", self.fixtures / "wide.mp4", "--frames", "2",
            "--frame-prefix", "audio%02d", "--json",
        )
        report = json.loads(result.stdout)
        self.assertTrue(report["has_audio"])
        self.assertAlmostEqual(report["duration"], 2.0, delta=0.06)
        intervals = report["non_silent_intervals"]
        self.assertEqual(len(intervals), 1)
        self.assertAlmostEqual(intervals[0]["start"], 0.35, delta=0.1)
        self.assertAlmostEqual(intervals[0]["end"], 1.65, delta=0.1)
        self.assertLess(report["volume"]["mean_db"], report["volume"]["max_db"])
        self.assertEqual(len(report["frames"]), 1)
        self.assertAlmostEqual(report["frames"][0]["time"], 1.0, delta=0.1)
        self.assert_png("audio%02d-speech1.png")

    def test_audio_qc_no_track_and_mono(self):
        result = self.cli("audio_qc.py", self.fixtures / "silent.mp4", "--json")
        report = json.loads(result.stdout)
        self.assertFalse(report["has_audio"])
        self.assertEqual(report["non_silent_intervals"], [])
        self.assertEqual(report["volume"], {"mean_db": None, "max_db": None})
        result = self.cli("audio_qc.py", self.fixtures / "portrait.mp4")
        self.assertIn("audio: aac 44100Hz channels=1", result.stdout)

    def test_audio_qc_fully_silent_track(self):
        source = self.work / "silence.mp4"
        self.ffmpeg(
            "-i", self.fixtures / "silent.mp4", "-f", "lavfi", "-i",
            "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
            "-shortest", "-c:v", "copy", "-c:a", "aac", source,
        )
        result = self.cli("audio_qc.py", source, "--json")
        report = json.loads(result.stdout)
        self.assertTrue(report["has_audio"])
        self.assertEqual(report["non_silent_intervals"], [])
        self.assertEqual(len(report["silence_intervals"]), 1)

    def test_audio_qc_invalid_arguments_and_file(self):
        invalid = self.work / "invalid.mp4"
        invalid.write_bytes(b"synthetic invalid container")
        for args in ((invalid,), (self.fixtures / "wide.mp4", "--threshold", "nan"),
                     (self.fixtures / "wide.mp4", "--min-silence", "-1"),
                     (self.fixtures / "wide.mp4", "--frames", "1")):
            result = self.cli("audio_qc.py", *args, "--json", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_audio_qc_default_overwrite_protection(self):
        marker = self.work / "review-speech1.png"
        marker.write_bytes(b"existing content")
        args = (self.fixtures / "wide.mp4", "--frames", "1", "--frame-prefix", "review")
        result = self.cli("audio_qc.py", *args, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_bytes(), b"existing content")
        self.cli("audio_qc.py", *args, "--force")
        self.assert_png(marker.name)

    def concat(self, paths):
        for index, path in enumerate(paths):
            (self.work / f"seg{index}.mp4").write_bytes(path.read_bytes())
        (self.work / "concat.txt").write_text(
            "".join(f"file 'seg{index}.mp4'\n" for index in range(len(paths))),
            encoding="ascii",
        )
        output = self.work / "joined.mp4"
        self.ffmpeg("-f", "concat", "-safe", "1", "-i", "concat.txt", "-c",
                    "copy", output.name, cwd=self.work)
        self.ffmpeg("-xerror", "-i", output, "-f", "null", "-")
        return self.probe(output)

    def test_compatible_concat_stream_copy(self):
        source = self.fixtures / "wide.mp4"
        probe = self.concat([source, source])
        self.assertAlmostEqual(float(probe["format"]["duration"]), 4, delta=0.15)
        self.assertEqual(probe["streams"][0]["nb_frames"], "96")
        self.assertEqual(probe["streams"][1]["channels"], 2)

    def test_mixed_spec_concat_after_individual_normalization(self):
        normalized = []
        scale = (
            "scale=320:180:force_original_aspect_ratio=decrease:"
            "force_divisible_by=2,pad=320:180:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30"
        )
        specifications = [
            ("wide.mp4", ("h264", 320, 180, "24/1"), ("48000", 2)),
            ("portrait.mp4", ("mpeg4", 240, 320, "30/1"), ("44100", 1)),
            ("silent.mp4", ("h264", 256, 144, "25/1"), None),
        ]
        for name, video_spec, audio_spec in specifications:
            source = self.fixtures / name
            streams = self.probe(source)["streams"]
            self.assertEqual(tuple(streams[0][key] for key in (
                "codec_name", "width", "height", "r_frame_rate")), video_spec)
            if audio_spec is None:
                self.assertEqual(len(streams), 1)
                audio = ("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                         "-map", "0:v:0", "-map", "1:a:0")
            else:
                self.assertEqual((streams[1]["sample_rate"], streams[1]["channels"]),
                                 audio_spec)
                audio = ("-map", "0:v:0", "-map", "0:a:0", "-af", "apad")
            output = self.work / f"normalized-{name}"
            self.ffmpeg(
                "-i", source, *audio, "-vf", scale, "-shortest", "-c:v", "libx264",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", output,
            )
            normalized.append(output)
            video, sound = self.probe(output)["streams"]
            self.assertEqual(tuple(video[key] for key in (
                "codec_name", "width", "height", "r_frame_rate", "pix_fmt")),
                ("h264", 320, 180, "30/1", "yuv420p"))
            self.assertEqual((sound["codec_name"], sound["sample_rate"], sound["channels"]),
                             ("aac", "48000", 2))
        report = json.loads(self.cli("audio_qc.py", normalized[-1], "--json").stdout)
        self.assertTrue(report["has_audio"])
        self.assertEqual(report["non_silent_intervals"], [])
        probe = self.concat(normalized)
        self.assertAlmostEqual(float(probe["format"]["duration"]), 6, delta=0.2)
        self.assertEqual(probe["streams"][0]["nb_frames"], "180")

    def test_repair_trim_writes_separate_output(self):
        source = self.fixtures / "wide.mp4"
        original = hashlib.sha256(source.read_bytes()).digest()
        output = self.work / "trimmed.mp4"
        self.ffmpeg("-ss", "0.5", "-i", source, "-t", "1", "-c:v", "libx264",
                    "-c:a", "aac", output)
        self.assertAlmostEqual(float(self.probe(output)["format"]["duration"]),
                               1, delta=0.1)
        self.assertEqual(hashlib.sha256(source.read_bytes()).digest(), original)

    def test_audio_post_production_preserves_video_stream(self):
        source = self.fixtures / "wide.mp4"
        tone = self.work / "tone.wav"
        self.ffmpeg("-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000",
                    "-t", "1", "-ac", "2", tone)
        filters = {
            "replacement": "[1:a]adelay=250|250,volume=0.9,apad[a]",
            "mix": ("[1:a]volume=0.25[bed];"
                    "[0:a][bed]amix=inputs=2:duration=first:normalize=0[a]"),
            "loudness": "[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]",
            "tempo": "[0:a]atempo=1.05[a]",
        }
        expected_hash = self.stream_hash(source, "0:v")
        original_audio = self.stream_hash(source, "0:a")
        for operation, filter_spec in filters.items():
            with self.subTest(operation=operation):
                output = self.work / f"{operation}.mp4"
                self.ffmpeg(
                    "-i", source, "-i", tone, "-filter_complex", filter_spec,
                    "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-ar", "48000", "-ac", "2",
                    *(("-shortest",) if operation == "replacement" else ()), output,
                )
                self.assertEqual(self.stream_hash(output, "0:v"), expected_hash)
                self.assertNotEqual(self.stream_hash(output, "0:a"), original_audio)

    def test_burn_subtitle(self):
        source = self.fixtures / "wide.mp4"
        (self.work / "subs.srt").write_text(
            "1\n00:00:00,300 --> 00:00:01,500\nSynthetic caption\n", encoding="ascii"
        )
        output = self.work / "subtitled.mp4"
        self.ffmpeg("-i", source, "-vf", "subtitles=subs.srt", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", output, cwd=self.work)
        self.assertEqual(self.stream_hash(output, "0:a"), self.stream_hash(source, "0:a"))
        self.ffmpeg("-xerror", "-i", output, "-f", "null", "-")
        report = self.probe(output)
        self.assertEqual(report["streams"][0]["nb_frames"], "48")
