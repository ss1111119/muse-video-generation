#!/usr/bin/env python3
"""並排對照圖：角色參考圖放最左，右邊排影片均勻抽出的 N 幀。

用法: compare_sheet.py <reference_image> <video> [n=5] [output.png]
          [--height 360] [--ref-crop W:H:X:Y] [--force]
輸出: 一張 PNG，順序為「參考圖、第 1 幀 ... 第 N 幀」，各幀時間印在 stdout。
--ref-crop 以像素裁切參考圖（例如只取臉部附近），由使用者指定範圍。

只做縮放與排版，供人工及 agent 目視比對臉型、五官、髮型與年齡感；
不做人臉偵測、辨識或任何臉部特徵計算。只呼叫本機 ffprobe/ffmpeg
（參數陣列，無 shell），不聯網，只寫入指定的 PNG，預設不覆蓋既有檔案。
"""
import argparse
import math
import os
import re
import subprocess
import sys
import tempfile


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def duration(video):
    r = run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
             "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", video])
    d = float(r.stdout.strip())
    if not math.isfinite(d) or d <= 0:
        sys.exit("input must have a positive finite duration")
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("reference")
    ap.add_argument("video")
    ap.add_argument("n", nargs="?", type=int, default=5)
    ap.add_argument("output", nargs="?")
    ap.add_argument("--height", type=int, default=360)
    ap.add_argument("--ref-crop", metavar="W:H:X:Y")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if a.n < 1:
        sys.exit("n must be >= 1")
    if not 64 <= a.height <= 2160:
        sys.exit("height must be between 64 and 2160")
    if a.ref_crop and not re.fullmatch(r"\d+:\d+:\d+:\d+", a.ref_crop):
        sys.exit("--ref-crop must be W:H:X:Y in pixels")
    ref, video = os.path.abspath(a.reference), os.path.abspath(a.video)
    for p in (ref, video):
        if not os.path.isfile(p):
            sys.exit(f"input must be a regular file on local storage: {p}")
    out = a.output or os.path.splitext(os.path.basename(video))[0] + "-compare.png"
    out = os.path.abspath(out)
    if os.path.lexists(out):
        if os.path.islink(out) or any(os.path.samefile(out, p) for p in (ref, video)):
            sys.exit("refusing to write through a symlink or into an input file")
        if not a.force:
            sys.exit(f"refusing to overwrite existing file (use --force): {out}")

    dur = duration(video)
    times = [dur * (i + 0.5) / a.n for i in range(a.n)]
    with tempfile.TemporaryDirectory() as tmp:
        frames = []
        for i, t in enumerate(times):
            f = os.path.join(tmp, f"f{i + 1}.png")
            run(["ffmpeg", "-nostdin", "-n", "-loglevel", "error",
                 "-abort_on", "empty_output", "-protocol_whitelist", "file",
                 "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                 "-update", "1", f])
            frames.append(f)
        inputs, chains = [], []
        for i, p in enumerate([ref] + frames):
            inputs += ["-i", p]
            crop = f"crop={a.ref_crop}," if i == 0 and a.ref_crop else ""
            chains.append(f"[{i}:v]{crop}scale=-2:{a.height},setsar=1,"
                          f"pad=iw+8:ih:0:0:white[v{i}]")
        labels = "".join(f"[v{i}]" for i in range(len(frames) + 1))
        graph = ";".join(chains) + f";{labels}hstack=inputs={len(frames) + 1}"
        run(["ffmpeg", "-nostdin", "-y" if a.force else "-n", "-loglevel",
             "error", "-protocol_whitelist", "file", *inputs,
             "-filter_complex", graph, "-frames:v", "1", "-update", "1", out])
    print(out)
    print("order: reference, " + ", ".join(f"{t:.2f}s" for t in times))


if __name__ == "__main__":
    main()
