"""族語配音腳本：用本機假伺服器測試，不連線到外部網站。"""

import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest import mock
import urllib.parse
import wave

SCRIPT = (Path(__file__).resolve().parents[1] / "video-generation" / "bin"
          / "formosan_voice.py")
spec = importlib.util.spec_from_file_location("formosan_voice", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
DIALECT, TEXT = "萬大泰雅語", "lokah su' ʉ"
VOICES = ["四季泰雅語_女聲", "萬大泰雅語_女聲1", "萬大泰雅語_女聲2"]


def tone(seconds):
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, 24000, 0, "NONE", ""))
        audio.writeframes((b"\x00\x20" * 24 + b"\x00\xe0" * 24) * int(500 * seconds))
    return data.getvalue()


class FakeSystem(BaseHTTPRequestHandler):
    languages, received, audio = {}, [], b""

    def log_message(self, *args):
        pass

    def reply(self, body):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        session = body["session_hash"]
        if self.path.endswith("/lambda"):
            self.languages[session] = body["data"][0]
            result = [{"choices": [[v, v] for v in VOICES]}]
        elif self.languages.get(session) == "泰雅語":
            self.received.append(body["data"])
            result = [{"path": "/x/語音 1.wav"}]
        else:
            result = None
        FakeSystem.result = result
        self.reply(b'{"event_id": "e1"}')

    def do_GET(self):
        if "/file=" in self.path:
            assert urllib.parse.unquote(self.path).endswith("/x/語音 1.wav")
            return self.reply(self.audio)
        event = "complete" if self.result else "error"
        self.reply(f"event: heartbeat\ndata: null\n\nevent: {event}\n"
                   f"data:{json.dumps(self.result)}\r\n\r\n".encode())


class FormosanTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        FakeSystem.received, FakeSystem.audio = [], tone(1)
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeSystem)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        patch = mock.patch.object(
            tool, "BASE", f"http://127.0.0.1:{server.server_port}/")
        patch.start()
        self.addCleanup(patch.stop)

    def run_tool(self, *args):
        output = io.StringIO()
        output.reconfigure = lambda **_: None
        with mock.patch.object(sys, "argv", ["tool", *map(str, args)]), \
                mock.patch.object(sys, "stderr", output), \
                contextlib.redirect_stdout(output):
            tool.main()
        return output.getvalue()

    def ffmpeg(self, *args):
        return subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *map(str, args)],
                              check=True, capture_output=True, timeout=45).stdout

    def test_say_sends_text_verbatim_and_never_overwrites(self):
        target = self.work / "a.wav"
        result = json.loads(self.run_tool("say", DIALECT, TEXT, target))
        self.assertEqual(FakeSystem.received, [["萬大泰雅語_女聲1", TEXT]])
        self.assertEqual(result["seconds"], 1.0)
        self.assertEqual(target.read_bytes(), FakeSystem.audio)
        with self.assertRaisesRegex(SystemExit, "已存在"):
            self.run_tool("say", DIALECT, TEXT, target)
        self.assertEqual(len(FakeSystem.received), 1)
        self.run_tool("say", DIALECT, "a", self.work / "a2.wav", "--voice", "女聲2")
        self.assertEqual(FakeSystem.received[-1], ["萬大泰雅語_女聲2", "a"])

    def test_say_rejects_bad_requests(self):
        target = self.work / "b.wav"
        for dialect, text, message, extra in (
                ("English", "a", "認不出", ()), ("泰雅語", "a", "不要自行替換", ()),
                ("汶水泰雅語", "a", "不要自行替換", ()),
                (DIALECT, "a", "沒有「男聲」", ("--voice", "男聲")),
                (DIALECT, " ", "空的", ()), (DIALECT, "a" * 301, "上限", ())):
            with self.assertRaisesRegex(SystemExit, message):
                self.run_tool("say", dialect, text, target, *extra)
        self.assertEqual(FakeSystem.received, [])
        for broken in (b"<html>error</html>", tone(1)[:-100], tone(0)):
            FakeSystem.audio = broken
            with self.assertRaisesRegex(SystemExit, "不是完整的 WAV"):
                self.run_tool("say", DIALECT, "a", target)
        self.assertFalse(target.exists())
        with mock.patch.object(tool, "BASE", "http://127.0.0.1:9/"), \
                self.assertRaisesRegex(SystemExit, "連不上"):
            self.run_tool("voices", "泰雅語")
        with self.assertRaisesRegex(SystemExit, "回報錯誤"):
            tool.call("default_speaker_tts", ["x", "a"], "new-session")

    def test_dub_keeps_picture_and_places_voice(self):
        clip, voice, out = (self.work / n for n in ("c.mp4", "v.wav", "o.mp4"))
        voice.write_bytes(tone(1))
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
                    "-f", "lavfi", "-i", "sine=frequency=300", "-t", "3",
                    "-pix_fmt", "yuv420p", clip)
        self.run_tool("dub", clip, out, "--line", voice, "1.5")
        frames = [self.ffmpeg("-i", p, "-map", "0:v", "-c", "copy",
                              "-f", "streamhash", "-") for p in (clip, out)]
        self.assertEqual(*frames)
        pcm = self.ffmpeg("-i", out, "-ac", "1", "-ar", "8000", "-f", "s16le", "-")
        peak = [max(abs(int.from_bytes(pcm[i:i + 2], "little", signed=True))
                    for i in range(int(a * 16000), int(b * 16000), 2))
                for a, b in ((0, 1.4), (1.6, 2.4), (2.6, 2.95))]
        self.assertLess(peak[0], 100)
        self.assertGreater(peak[1], 1000)
        self.assertLess(peak[2], 100)
        bad = self.work / "x.mp4"
        for at in ("2.5", "2.03", "-1", "nan", "abc"):
            with self.assertRaisesRegex(SystemExit, "超出"):
                tool.dub(str(clip), str(bad), [(str(voice), at)])
        with self.assertRaisesRegex(SystemExit, "重疊"):
            self.run_tool("dub", clip, bad, "--line", voice, "0", "--line", voice, "0.5")
        self.assertFalse(bad.exists())
        before = out.read_bytes()
        with self.assertRaisesRegex(SystemExit, "已存在"):
            self.run_tool("dub", clip, out, "--line", voice, "1")
        self.assertEqual(out.read_bytes(), before)

    def test_dub_uses_picture_length_and_several_lines(self):
        clip, voice, out = (self.work / n for n in ("c.mkv", "v.wav", "o.mp4"))
        voice.write_bytes(tone(0.5))
        self.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=2",
                    "-f", "lavfi", "-i", "sine=frequency=300:duration=5",
                    "-pix_fmt", "yuv420p", clip)
        with self.assertRaisesRegex(SystemExit, "超出"):
            self.run_tool("dub", clip, out, "--line", voice, "3")
        result = json.loads(self.run_tool(
            "dub", clip, out, "--line", voice, "1.4", "--line", voice, "0.2"))
        self.assertEqual([line["start"] for line in result["lines"]], [0.2, 1.4])
        pcm = self.ffmpeg("-i", out, "-ac", "1", "-ar", "8000", "-f", "s16le", "-")
        loud = [max(abs(int.from_bytes(pcm[i:i + 2], "little", signed=True))
                    for i in range(int(a * 16000), int(b * 16000), 2)) > 1000
                for a, b in ((0.3, 0.6), (0.9, 1.3), (1.5, 1.8))]
        self.assertEqual(loud, [True, False, True])


if __name__ == "__main__":
    unittest.main()
