#!/usr/bin/env python3
"""半自動音訊／嘴型輔助 QC。

用法:
  audio_qc.py <video> [--threshold -35] [--min-silence 0.3]
              [--frames N --frame-prefix PREFIX] [--force] [--json]

輸出視訊／音訊規格、silencedetect 估計的靜音與非靜音區間、
volumedetect 平均／最大音量；可選在非靜音區間中點抽幀，
供人工對照嘴巴開合大方向。

silencedetect 只估計聲音能量區間，不是語音或音節辨識；
本腳本不能證明台詞逐字正確、發音正確或逐音節對嘴。

只以參數陣列呼叫本機 ffprobe/ffmpeg，不聯網、不讀憑證、不用 shell。
抽幀預設拒絕覆蓋既有檔案，加 --force 才覆蓋。
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, encoding="utf-8",
                              errors="replace", check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        detail = error.stderr.strip() if isinstance(
            error, subprocess.CalledProcessError) else str(error)
        sys.exit(f"{cmd[0]} failed: {detail}")


def probe(video):
    r = run([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,"
        "r_frame_rate,sample_rate,channels",
        "-of", "json", video,
    ])
    data = json.loads(r.stdout)
    try:
        duration = float(data.get("format", {}).get("duration", 0) or 0)
    except ValueError:
        sys.exit("input must have a positive finite duration")
    if not math.isfinite(duration) or duration <= 0:
        sys.exit("input must have a positive finite duration")
    streams = data.get("streams", [])
    return duration, streams


def silence_intervals(video, threshold, min_silence):
    r = run([
        "ffmpeg", "-nostdin", "-xerror", "-protocol_whitelist", "file",
        "-i", video, "-vn", "-af",
        f"silencedetect=noise={threshold}dB:d={min_silence}",
        "-f", "null", "-",
    ])
    text = r.stderr
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[0-9.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*(-?[0-9.]+)", text)]
    intervals = []
    for i, start in enumerate(starts):
        end = ends[i] if i < len(ends) else None
        intervals.append((start, end))
    return intervals


def non_silent_intervals(duration, silences):
    result = []
    cursor = 0.0
    for start, end in silences:
        if start > cursor:
            result.append((cursor, min(start, duration)))
        cursor = max(cursor, end if end is not None else duration)
    if cursor < duration:
        result.append((cursor, duration))
    return [(round(a, 3), round(b, 3)) for a, b in result if b - a > 0.05]


def volume_stats(video):
    r = run([
        "ffmpeg", "-nostdin", "-xerror", "-protocol_whitelist", "file",
        "-i", video, "-vn", "-af", "volumedetect", "-f", "null", "-",
    ])
    mean = re.search(r"mean_volume:\s*(-?[0-9.]+) dB", r.stderr)
    peak = re.search(r"max_volume:\s*(-?[0-9.]+) dB", r.stderr)
    return {
        "mean_db": float(mean.group(1)) if mean else None,
        "max_db": float(peak.group(1)) if peak else None,
    }


def extract_frames(video, intervals, count, prefix, force):
    chosen = intervals[:count]
    outputs = [f"{prefix}-speech{i + 1}.png" for i in range(len(chosen))]
    existing = [o for o in outputs if os.path.lexists(o)]
    if any(os.path.islink(o) or (os.path.exists(o) and
                                os.path.samefile(o, video)) for o in existing):
        sys.exit("refusing to write through a symlink or into the input file")
    if existing and not force:
        print("refusing to overwrite existing files (use --force):",
              file=sys.stderr)
        for path in existing:
            print(path, file=sys.stderr)
        sys.exit(1)
    frames = []
    for (start, end), out in zip(chosen, outputs):
        t = (start + end) / 2
        run([
            "ffmpeg", "-nostdin", "-y" if force else "-n", "-loglevel",
            "error", "-abort_on", "empty_output", "-protocol_whitelist",
            "file", "-ss", f"{t:.3f}", "-i", video, "-vframes", "1",
            "-update", "1", os.path.abspath(out),
        ])
        frames.append({"time": round(t, 3), "file": out})
    return frames


def main():
    parser = argparse.ArgumentParser(
        description="Semi-automatic audio/lip-sync helper QC "
                    "(silence intervals + volume + optional frames).")
    parser.add_argument("video")
    parser.add_argument("--threshold", type=float, default=-35,
                        help="silencedetect noise threshold in dB "
                             "(default -35)")
    parser.add_argument("--min-silence", type=float, default=0.3,
                        help="minimum silence duration in seconds "
                             "(default 0.3)")
    parser.add_argument("--frames", type=int, default=0,
                        help="extract a frame at the midpoint of up to N "
                             "non-silent intervals")
    parser.add_argument("--frame-prefix", default=None,
                        help="output prefix for --frames")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing frame files")
    parser.add_argument("--json", action="store_true",
                        help="print JSON instead of text")
    args = parser.parse_args()

    video = os.path.abspath(args.video)
    if not os.path.isfile(video):
        print(f"file not found: {args.video}", file=sys.stderr)
        sys.exit(1)
    if args.frames < 0:
        print("--frames must be >= 0", file=sys.stderr)
        sys.exit(1)
    if args.frames and not args.frame_prefix:
        print("--frames requires --frame-prefix", file=sys.stderr)
        sys.exit(1)
    if not math.isfinite(args.threshold):
        parser.error("--threshold must be finite")
    if not math.isfinite(args.min_silence) or args.min_silence < 0:
        parser.error("--min-silence must be finite and >= 0")

    duration, streams = probe(video)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    silences = silence_intervals(video, args.threshold,
                                 args.min_silence) if has_audio else []
    silences = [(round(a, 3), round(b, 3) if b is not None else None)
                for a, b in silences]
    speech = non_silent_intervals(duration, silences) if has_audio else []
    volume = volume_stats(video) if has_audio else {
        "mean_db": None, "max_db": None}
    frames = []
    if args.frames and speech:
        frames = extract_frames(video, speech, args.frames,
                                args.frame_prefix, args.force)

    report = {
        "file": args.video,
        "duration": round(duration, 3),
        "streams": streams,
        "has_audio": has_audio,
        "threshold_db": args.threshold,
        "min_silence_s": args.min_silence,
        "silence_intervals": [
            {"start": a, "end": b} for a, b in silences],
        "non_silent_intervals": [
            {"start": a, "end": b} for a, b in speech],
        "volume": volume,
        "frames": frames,
        "note": "silencedetect estimates sound-energy intervals only; "
                "it does not verify exact dialogue, pronunciation, "
                "or per-syllable lip sync. Human viewing/listening "
                "acceptance is still required.",
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    print(f"file: {args.video}")
    print(f"duration: {duration:.3f}s")
    for s in streams:
        if s.get("codec_type") == "video":
            print(f"video: {s.get('codec_name')} {s.get('width')}x"
                  f"{s.get('height')} fps={s.get('r_frame_rate')}")
        elif s.get("codec_type") == "audio":
            print(f"audio: {s.get('codec_name')} "
                  f"{s.get('sample_rate')}Hz channels={s.get('channels')}")
    if not has_audio:
        print("audio: none")
    print(f"silencedetect: threshold={args.threshold}dB "
          f"min_silence={args.min_silence}s")
    print("silence intervals (estimated):")
    for a, b in silences:
        print(f"  {a:.3f} - {b if b is not None else duration:.3f}")
    print("non-silent intervals (estimated, not speech recognition):")
    for a, b in speech:
        print(f"  {a:.3f} - {b:.3f}")
    print(f"volume: mean={volume['mean_db']} dB max={volume['max_db']} dB")
    for frame in frames:
        print(f"frame: {frame['file']} at {frame['time']:.3f}s")
    print("note: " + report["note"])


if __name__ == "__main__":
    main()
