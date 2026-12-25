#!/usr/bin/env python3
"""抽幀自查：從影片中按時間均勻抽 N 幀，驗證提示詞是否被吃進。

用法: extract_frames.py <video> [n=4] [out_prefix] [--range START:END] [--force]
輸出: <out_prefix>-f1.png ... <out_prefix>-fN.png
--range 以秒指定區間，只在該段均勻抽幀，用於轉頭、說話或疑似失真的片段。
預設不覆蓋既有檔案：任一輸出檔已存在就中止並列出，加 --force 才覆蓋。

只呼叫本機 ffprobe/ffmpeg（參數陣列，無 shell），不聯網、不讀憑證，
只寫入指定的 PNG。改編自 masonmosen/muse-video-prompt-skill（MIT），
見 ../SOURCES.md。
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile


def packet_end(path):
    """容器沒有記錄視訊流長度時，用最後一個視訊封包的結束時間。"""
    r = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-select_streams", "v:0", "-show_entries",
        "packet=pts_time,duration_time:format=start_time",
        "-of", "json", path],
        capture_output=True, text=True, check=True)
    info = json.loads(r.stdout)
    offset = float(info.get("format", {}).get("start_time") or 0)
    ends = [float(p["pts_time"]) + float(p.get("duration_time") or 0)
            for p in info.get("packets", []) if "pts_time" in p]
    return max(ends) - offset if ends else 0.0


def main():
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv[1:]
    window = None
    if "--range" in args:
        at = args.index("--range")
        try:
            window = tuple(float(v) for v in args[at + 1].split(":"))
        except (IndexError, ValueError):
            sys.exit("--range must be START:END in seconds")
        if (len(window) != 2 or not all(map(math.isfinite, window))
                or not 0 <= window[0] < window[1]):
            sys.exit("--range must be START:END in seconds, with START < END")
        del args[at:at + 2]
    if not args:
        print("usage: extract_frames.py <video> [n=4] [out_prefix] "
              "[--range START:END] [--force]")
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
         "-select_streams", "v:0", "-show_entries",
         "stream=duration:format=start_time"
         + (":frame=best_effort_timestamp_time" if window else ""),
         "-of", "json", video],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)
    if not info.get("streams"):
        sys.exit("input has no video stream")
    # 音軌可能比視訊長，優先用視訊流的長度。
    container = info.get("format", {})
    dur = float(info["streams"][0].get("duration") or 0) or packet_end(video)
    if not math.isfinite(dur) or dur <= 0:
        sys.exit("input must have a positive finite duration")
    start, end = window or (0.0, dur)
    if end > dur + 0.001:
        sys.exit(f"--range ends after the video ({dur:.3f}s)")
    times = [start + (end - start) * (i + 0.5) / n for i in range(n)]
    if window:
        # 取該時間點正在顯示的影格，可變幀率時才不會跳到區間之後。
        offset = float(container.get("start_time") or 0)
        shown = sorted(float(f["best_effort_timestamp_time"]) - offset
                       for f in info.get("frames", [])
                       if "best_effort_timestamp_time" in f)
        if not shown:
            sys.exit("could not read frame timestamps")
        times = [max([p for p in shown if p <= t + 0.0005] or shown[:1])
                 for t in times]
        times = [max(0.0, t - 0.0005) for t in times]

    # 全部抽完才寫入，並以獨占模式建立，不留半套也不會互相覆蓋。
    with tempfile.TemporaryDirectory() as tmp:
        staged = [os.path.join(tmp, f"{i}.png") for i in range(n)]
        for t, path in zip(times, staged):
            subprocess.run(
                ["ffmpeg", "-nostdin", "-n", "-loglevel", "error",
                 "-abort_on", "empty_output", "-protocol_whitelist", "file",
                 "-ss", f"{t:.6f}", "-i", video, "-map", "0:v:0", "-frames:v", "1",
                 "-update", "1", path],
                check=True,
            )
        for path, out in zip(staged, outputs):
            try:
                with open(path, "rb") as src, open(out, "wb" if force else "xb") as dst:
                    shutil.copyfileobj(src, dst)
            except FileExistsError:
                sys.exit(f"refusing to overwrite existing file (use --force): {out}")
            print(out)


if __name__ == "__main__":
    main()
