#!/usr/bin/env python3
"""臺灣原住民族語配音：查配音員、合成語音、把語音放進影片。

  python3 formosan_voice.py voices [族語別]
  python3 formosan_voice.py say <語言別> <台詞> <output.wav> [--voice 女聲]
  python3 formosan_voice.py dub <video> <output.mp4> --line <voice.wav> <秒> ...

voices 和 say 會連線到原住民族語言研究發展基金會的族語語音合成系統，
say 會把台詞文字送過去；dub 只在本機用 ffmpeg 處理。台詞原樣送出，不改
拼寫。合成成功不代表發音正確，須由熟悉該族語的人確認。不覆蓋既有檔案。
"""
import argparse
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import wave

BASE = "https://ai-labs.ilrdf.org.tw/hnang-kari-ai-asi-sluhay/gradio_api/"
LANGUAGES = (
    "阿美語", "泰雅語", "排灣語", "布農語", "卑南語", "魯凱語", "鄒語", "賽夏語",
    "雅美語", "邵語", "噶瑪蘭語", "太魯閣語", "撒奇萊雅語", "賽德克語",
    "拉阿魯哇語", "卡那卡那富語",
)
MAX_CHARS = 300
MAX_BYTES = 50_000_000
MAX_WAIT = 300  # Muse 會先停下來等用戶允許連線，等待時間也算在內


def call(endpoint, data, session):
    """呼叫 Gradio 端點；同一個 session 才會記得先前選的族語別。"""
    url = BASE + "call/" + endpoint
    body = json.dumps({"data": data, "session_hash": session}).encode()
    request = urllib.request.Request(
        url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=MAX_WAIT) as response:
        event = json.load(response)["event_id"]
    deadline = time.monotonic() + MAX_WAIT
    name, lines = "", []
    with urllib.request.urlopen(f"{url}/{event}", timeout=MAX_WAIT) as response:
        for raw in response:
            if time.monotonic() > deadline:
                raise SystemExit("合成系統等候過久，請稍後再試")
            line = raw.decode("utf-8").rstrip("\r\n")
            if line:
                key, _, value = line.partition(":")
                if key == "event":
                    name = value.strip()
                elif key == "data":
                    lines.append(value.strip())
                continue
            if name == "complete":
                return json.loads("\n".join(lines))
            if name == "error":
                raise SystemExit(f"合成系統回報錯誤：{' '.join(lines)}")
            name, lines = "", []
    raise SystemExit("合成系統沒有回傳結果，請稍後再試")


def list_voices(language, session):
    return [choice[1] for choice in call("lambda", [language], session)[0]["choices"]]


def pick_voice(dialect, wanted, available):
    """只在指定的語言別裡選；不拿同族的其他語言別代替。"""
    voices = [name for name in available if name.rsplit("_", 1)[0] == dialect]
    if not voices:
        raise SystemExit(f"沒有「{dialect}」的配音員。可用的語言別："
                         f"{'、'.join(dict.fromkeys(v.rsplit('_', 1)[0] for v in available))}。"
                         "請用戶確認，不要自行替換")
    matches = [name for name in voices if name.rsplit("_", 1)[1].startswith(wanted)]
    if not matches:
        raise SystemExit(f"{dialect}沒有「{wanted}」。可用：{'、'.join(voices)}")
    return matches[0]


def refuse_existing(path):
    if os.path.lexists(path):
        raise SystemExit(f"檔案已存在，不覆蓋，請換檔名：{path}")


def say(dialect, text, output, wanted=""):
    if not text.strip():
        raise SystemExit("台詞是空的")
    if len(text) > MAX_CHARS:
        raise SystemExit(f"台詞 {len(text)} 字元，上限 {MAX_CHARS}；請按句子分段合成")
    refuse_existing(output)
    languages = [name for name in LANGUAGES if dialect.endswith(name)]
    if not languages:
        raise SystemExit(f"認不出語言別：{dialect}。先用 voices 查名稱")
    session = uuid.uuid4().hex
    voice = pick_voice(dialect, wanted, list_voices(languages[0], session))
    result = call("default_speaker_tts", [voice, text], session)
    url = BASE + "file=" + urllib.parse.quote(result[0]["path"])
    with urllib.request.urlopen(url, timeout=MAX_WAIT) as response:
        audio = response.read(MAX_BYTES + 1)
    try:
        with wave.open(io.BytesIO(audio)) as sound:
            seconds = sound.getnframes() / sound.getframerate()
            complete = len(sound.readframes(sound.getnframes())) == (
                sound.getnframes() * sound.getnchannels() * sound.getsampwidth())
    except (wave.Error, EOFError):
        seconds, complete = 0, False
    if len(audio) > MAX_BYTES or not complete or not seconds:
        raise SystemExit("下載的內容不是完整的 WAV，沒有存檔")
    with open(output, "xb") as target:
        target.write(audio)
    return {"output": output, "voice": voice, "text": text,
            "seconds": round(seconds, 2)}


def probe(path, stream, entries):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
         "-select_streams", stream, "-show_entries", entries,
         "-of", "json", path],
        capture_output=True, text=True, check=True, timeout=120)
    return json.loads(result.stdout)


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def video_length(path):
    info = probe(path, "v:0", "stream=duration:format=start_time")
    if not info.get("streams"):
        raise SystemExit(f"{path} 沒有影像")
    length = number(info["streams"][0].get("duration"))
    if not length:  # 容器沒有記錄影像長度時，以最後一個影像封包為準
        packets = probe(path, "v:0", "packet=pts_time,duration_time")["packets"]
        ends = [number(p["pts_time"]) + number(p.get("duration_time"))
                for p in packets if "pts_time" in p]
        length = max(ends, default=0) - number(info["format"].get("start_time"))
    return length


def voice_length(path):
    info = probe(path, "a:0", "stream=duration:format=duration")
    if not info.get("streams"):
        raise SystemExit(f"{path} 沒有聲音")
    length = (number(info["streams"][0].get("duration"))
              or number(info["format"].get("duration")))
    if not length:
        raise SystemExit(f"讀不到語音長度，請先轉成 WAV：{path}")
    return length


def dub(video, output, lines):
    refuse_existing(output)
    length, placed = video_length(video), []
    for path, start in lines:
        try:
            start = float(start)
        except ValueError:
            start = math.nan
        spoken = voice_length(path)
        if not math.isfinite(start) or start < 0 or start + spoken > length:
            raise SystemExit(f"{path}（{spoken:.2f} 秒）從指定秒數開始會超出影片"
                             f"（{length:.2f} 秒），或秒數無效")
        placed.append((start, start + spoken, path))
    placed.sort()
    for before, after in zip(placed, placed[1:]):
        if after[0] < before[1]:
            raise SystemExit(f"兩句語音重疊：{before[2]}、{after[2]}")
    # 合成音檔峰值常貼近 0 dB，降 1.5 dB 避免轉 AAC 時破音；不變速、不變調
    chain = "".join(
        f"[{n}:a:0]aresample=48000,aformat=channel_layouts=stereo,"
        f"volume=-1.5dB,adelay={round(item[0] * 1000)}:all=1[v{n}];"
        for n, item in enumerate(placed, 1))
    chain += "".join(f"[v{n}]" for n in range(1, len(placed) + 1))
    chain += f"amix=inputs={len(placed)}:normalize=0,apad[a]"
    inputs = [part for path in [video, *(item[2] for item in placed)]
              for part in ("-protocol_whitelist", "file", "-i", path)]
    with tempfile.TemporaryDirectory() as folder:
        draft = os.path.join(folder, "draft" + os.path.splitext(output)[1])
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", *inputs,
             "-filter_complex", chain, "-map", "0:v:0", "-map", "[a]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-t", f"{length:.6f}", draft],
            check=True, capture_output=True, text=True, timeout=600)
        with open(draft, "rb") as source, open(output, "xb") as target:
            while block := source.read(1 << 20):
                target.write(block)
    return {"output": output, "original_audio": "removed",
            "lines": [{"voice": path, "start": round(start, 2), "end": round(end, 2)}
                      for start, end, path in placed]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("voices", help="列出配音員")
    sub.add_argument("language", nargs="?", choices=LANGUAGES, metavar="族語別")
    sub = commands.add_parser("say", help="合成語音")
    sub.add_argument("dialect", metavar="語言別", help="例如 秀姑巒阿美語")
    sub.add_argument("text", metavar="台詞")
    sub.add_argument("output")
    sub.add_argument("--voice", default="", help="男聲、女聲或 女聲2；省略時用第一位")
    sub = commands.add_parser("dub", help="把語音放進影片，取代原本的聲音")
    sub.add_argument("video")
    sub.add_argument("output")
    sub.add_argument("--line", nargs=2, action="append", required=True,
                     metavar=("VOICE", "秒"), help="語音檔與開始秒數，可重複")
    args = parser.parse_args()
    try:
        if args.command == "voices":
            session = uuid.uuid4().hex
            for name in [args.language] if args.language else LANGUAGES:
                print(f"{name}：{'、'.join(list_voices(name, session))}")
            return
        if args.command == "say":
            result = say(args.dialect, args.text, args.output, args.voice)
        else:
            result = dub(args.video, args.output, args.line)
    except FileExistsError:
        raise SystemExit(f"檔案已存在，不覆蓋：{args.output}")
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"ffmpeg／ffprobe 失敗：{(error.stderr or '').strip()}")
    except subprocess.TimeoutExpired:
        raise SystemExit("ffmpeg／ffprobe 執行過久，已停止")
    except (urllib.error.URLError, TimeoutError) as error:
        raise SystemExit(f"連不上族語語音合成系統：{error}。若畫面有連線允許提示，請用戶按允許後重試一次；仍不行再改用網頁下載音檔")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
