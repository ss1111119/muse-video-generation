#!/usr/bin/env python3
"""接縫檢查：比對上一支的最後一格與下一支的第一格，並輸出接縫圖條。

用法: seam_check.py <previous_video> <next_video> [output.png]
          [--frames 3] [--height 240] [--force] [--json]
輸出: 接縫 PSNR、上一支結尾相鄰格 PSNR 中位數、初步判定，以及一張 PNG
（左邊是上一支最後 N 格，白色分隔後是下一支最前 N 格）。

判定（門檻來自 docs/validation.md 的實驗 03、04，只在少量素材驗證過）：
  continuous  接縫 PSNR >= 結尾中位數 - 3 dB
  new-shot    接縫 PSNR <= 16 dB
  uncertain   介於兩者之間、兩個條件同時成立、結尾畫面完全靜止，或影格太少
數值只是初篩，仍要看圖條確認動作連續；不代表整支影片或聲音沒有問題。

需要 FFmpeg 5.1 以上。只呼叫本機 ffprobe/ffmpeg（參數陣列，無 shell），不聯網，只寫入指定的 PNG，
預設不覆蓋既有檔案。
"""
import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

TAIL_FRAMES = 24
TAIL_SECONDS = 3.0
MARGIN_DB = 3.0
NEW_SHOT_DB = 16.0
PSNR_CAP = 99.0
INPUT = ["-protocol_whitelist", "file"]


def run(cmd, cwd=None):
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=True)
    except subprocess.CalledProcessError as error:
        sys.exit(f"{cmd[0]} failed: {error.stderr.strip()[-400:]}")


def ffmpeg(*args, cwd=None):
    return run(["ffmpeg", "-nostdin", "-loglevel", "error", *args], cwd=cwd)


def packet_end(path):
    """容器沒有記錄視訊流長度時，用最後一個視訊封包的結束時間。"""
    r = run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
             "-select_streams", "v:0", "-show_entries",
             "packet=pts_time,duration_time:format=start_time",
             "-of", "json", path])
    info = json.loads(r.stdout)
    offset = float(info.get("format", {}).get("start_time") or 0)
    ends = [float(p["pts_time"]) + float(p.get("duration_time") or 0)
            for p in info.get("packets", []) if "pts_time" in p]
    return max(ends) - offset if ends else 0.0


def probe(path):
    """回傳視訊流資訊與長度；音軌可能比視訊長，所以優先用視訊流的長度。"""
    r = run(["ffprobe", "-v", "error", *INPUT, "-select_streams", "v:0",
             "-show_entries", "stream=width,height,duration",
             "-of", "json", path])
    data = json.loads(r.stdout)
    if not data.get("streams"):
        sys.exit("input has no video stream")
    stream = data["streams"][0]
    return stream, float(stream.get("duration") or 0)


def psnr(first, second, cwd):
    """每一對影格的平均 PSNR；完全相同時以 PSNR_CAP 表示。"""
    r = ffmpeg(*first, *second, "-lavfi", "[0:v][1:v]psnr=stats_file=-",
               "-f", "null", os.devnull, cwd=cwd)
    values = re.findall(r"psnr_avg:(\S+)", r.stdout)
    return [min(float(v), PSNR_CAP) for v in values]


def classify(seam, baseline):
    if baseline is None or baseline >= PSNR_CAP:
        return "uncertain"
    continuous = seam >= baseline - MARGIN_DB
    new_shot = seam <= NEW_SHOT_DB
    if continuous == new_shot:
        return "uncertain"
    return "continuous" if continuous else "new-shot"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("previous")
    ap.add_argument("next")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--frames", type=int, default=3)
    ap.add_argument("--height", type=int, default=240)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not 1 <= a.frames <= 8:
        sys.exit("--frames must be between 1 and 8")
    if not 64 <= a.height <= 2160:
        sys.exit("--height must be between 64 and 2160")
    clips = [os.path.abspath(p) for p in (a.previous, a.next)]
    for p in clips:
        if not os.path.isfile(p):
            sys.exit(f"input must be a regular file on local storage: {p}")
    stem = os.path.splitext(os.path.basename(clips[1]))[0]
    out = os.path.abspath(a.output or f"{stem}-seam.png")
    if os.path.lexists(out):
        if os.path.islink(out) or any(os.path.samefile(out, p) for p in clips):
            sys.exit("refusing to write through a symlink or into an input file")
        if not a.force:
            sys.exit(f"refusing to overwrite existing file (use --force): {out}")
    length = probe(clips[0])[1] or packet_end(clips[0])
    probe(clips[1])

    with tempfile.TemporaryDirectory() as tmp:
        ffmpeg(*INPUT, "-ss", f"{max(0.0, length - TAIL_SECONDS):.3f}",
               "-i", clips[0], "-map", "0:v:0",
               "-fps_mode", "passthrough", os.path.join(tmp, "tail%05d.png"))
        ffmpeg(*INPUT, "-i", clips[1], "-map", "0:v:0", "-fps_mode",
               "passthrough", "-frames:v", str(a.frames),
               os.path.join(tmp, "head%05d.png"))
        tail = sorted(f for f in os.listdir(tmp) if f.startswith("tail"))
        head = sorted(f for f in os.listdir(tmp) if f.startswith("head"))
        tail = tail[-TAIL_FRAMES:]
        if not tail or not head:
            sys.exit("could not read frames around the seam")
        # 解碼後才比尺寸，影片帶旋轉資訊時才會正確。
        sizes = [(s["width"], s["height"]) for s in
                 (probe(os.path.join(tmp, f))[0] for f in (tail[-1], head[0]))]
        if sizes[0] != sizes[1]:
            sys.exit(f"frame sizes differ: {sizes[0]} vs {sizes[1]}; "
                     "normalize the clips before comparing")

        pairs = []
        if len(tail) > 1:
            first = int(tail[0][4:9])
            pairs = psnr(["-start_number", str(first), "-i", "tail%05d.png"],
                         ["-start_number", str(first + 1), "-i", "tail%05d.png"],
                         tmp)[:len(tail) - 1]
        seam = psnr(["-i", tail[-1]], ["-i", head[0]], tmp)
        if len(pairs) != len(tail) - 1 or len(seam) != 1:
            sys.exit("could not measure PSNR around the seam")

        before = tail[-a.frames:]
        strip = before + head
        staged = os.path.join(tmp, "strip.png")
        inputs, chains = [], []
        for i, name in enumerate(strip):
            inputs += ["-i", name]
            gap = 24 if i == len(before) - 1 else 4
            chains.append(f"[{i}:v]scale=-2:{a.height},setsar=1,"
                          f"pad=iw+{gap}:ih:0:0:white[v{i}]")
        labels = "".join(f"[v{i}]" for i in range(len(strip)))
        ffmpeg(*inputs, "-filter_complex",
               ";".join(chains) + f";{labels}hstack=inputs={len(strip)}",
               "-frames:v", "1", "-update", "1", staged, cwd=tmp)
        # 以獨占模式建立輸出，兩個程序同時執行也不會互相覆蓋。
        try:
            with open(staged, "rb") as src, open(out, "wb" if a.force else "xb") as dst:
                shutil.copyfileobj(src, dst)
        except FileExistsError:
            sys.exit(f"refusing to overwrite existing file (use --force): {out}")

    # 至少要三格才有結尾的動態基準。
    baseline = statistics.median(pairs) if len(pairs) >= 2 else None
    result = {
        "seam_psnr_db": round(seam[0], 2),
        "tail_median_psnr_db": None if baseline is None else round(baseline, 2),
        "threshold_db": None if baseline is None else round(baseline - MARGIN_DB, 2),
        "verdict": classify(seam[0], baseline),
        "strip": out,
        "note": "preliminary numeric check; confirm motion on the strip",
    }
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for key, value in result.items():
            print(f"{key}: {value}")


if __name__ == "__main__":
    main()
