#!/usr/bin/env python3
"""抽幀自查：從影片中按時間均勻抽 N 幀，驗證提示詞是否被吃進。

用法: extract_frames.py <video> [n=4] [out_prefix] [--force]
輸出: <out_prefix>-f1.png ... <out_prefix>-fN.png
預設不覆蓋既有檔案：任一輸出檔已存在就中止並列出，加 --force 才覆蓋。

只呼叫本機 ffprobe/ffmpeg（參數陣列，無 shell），不聯網、不讀憑證，
只寫入指定的 PNG。改編自 masonmosen/muse-video-prompt-skill（MIT），
見 ../SOURCES.md。
"""
import math
import os
import subprocess
import sys


def main():
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv[1:]
    if not args:
        print("usage: extract_frames.py <video> [n=4] [out_prefix] [--force]")
        sys.exit(1)
    video = args[0]
    try:
        n = int(args[1]) if len(args) > 1 else 4
    except ValueError:
        sys.exit("n must be an integer")
    if n < 1:
        print("n must be >= 1")
        sys.exit(1)
    prefix = args[2] if len(args) > 2 else os.path.splitext(
        os.path.basename(video))[0]

    outputs = [f"{prefix}-f{i + 1}.png" for i in range(n)]
    video = os.path.abspath(video)
    if not os.path.isfile(video):
        sys.exit("input must be a regular file on local storage")
    existing = [o for o in outputs if os.path.lexists(o)]
    if any(os.path.islink(o) or (os.path.exists(o) and
                                os.path.samefile(o, video)) for o in existing):
        sys.exit("refusing to write through a symlink or into the input file")
    if existing and not force:
        print("refusing to overwrite existing files (use --force):")
        for o in existing:
            print(o)
        sys.exit(1)

    r = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
         "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", video],
        capture_output=True, text=True, check=True,
    )
    dur = float(r.stdout.strip())
    if not math.isfinite(dur) or dur <= 0:
        sys.exit("input must have a positive finite duration")
    for i in range(n):
        t = dur * (i + 0.5) / n
        out = outputs[i]
        subprocess.run(
            ["ffmpeg", "-nostdin", "-y" if force else "-n", "-loglevel",
             "error", "-abort_on", "empty_output", "-protocol_whitelist",
             "file", "-ss", str(t), "-i", video, "-vframes", "1",
             "-update", "1", os.path.abspath(out)],
            check=True,
        )
        print(out)


if __name__ == "__main__":
    main()
