# muse-video-generation

[繁體中文](README.md) · [Examples](examples/README.md) · [Validation](docs/validation.md)

This Muse Skill loads as `video-generation`. Fast mode shapes prompts and generates clips. Cinematic mode adds shot size, camera movement, focal length, composition, and lighting. Long-form mode confirms a storyboard, generates segments, stitches them, and checks the seams. Repair mode inspects an existing clip and chooses editing, audio post-production, local regeneration, or full regeneration.

The workflow includes verbatim dialogue tables, FFmpeg audio replacement and mixing, narrative cutaways, J-cuts and L-cuts, frame extraction, and audio QC. The default is a 10-second 16:9 clip with audio. Users can request another supported aspect ratio or add dialogue.

## Install in Muse

1. Extract `video-generation/` from the installation ZIP, or use the directory in this source tree.
2. Copy the entire directory into `custom-skills/` in your Muse workspace. Check that `custom-skills/video-generation/SKILL.md` and `skill.yaml` are siblings.
3. In Muse with its built-in video generation tool available, try a prompt from the [examples](examples/README.md). For a recurring character, copy the [character template](video-generation/references/characters.example.md) to `characters.md` next to the template. Keep private material outside version control.

Frame extraction, seam checks and audio QC require Python 3, FFmpeg, and FFprobe on `PATH`. Seam checks need FFmpeg 5.1 or later. Editing, stitching, and post-production also require the encoders and filters used by the workflow. Use trusted media on local storage and write results to a dedicated directory.

```text
python video-generation/bin/extract_frames.py clip.mp4 4 review
python video-generation/bin/audio_qc.py clip.mp4 --frames 2 --frame-prefix review --json
python video-generation/bin/seam_check.py previous.mp4 next.mp4 seam.png
python video-generation/bin/formosan_voice.py say 萬大泰雅語 "lokah su" voice.wav
python video-generation/bin/formosan_voice.py dub clip.mp4 dubbed.mp4 --line voice.wav 2.0
```

The [Formosan voice workflow](video-generation/references/formosan-language.md) covers 16 Taiwanese indigenous languages. `say` sends the line text to the speech synthesis system of the Indigenous Languages Research and Development Foundation. A fluent speaker must confirm the pronunciation.

Audio QC estimates sound-energy intervals. Dialogue, pronunciation, lip sync, transitions, and continuity require human viewing and listening. Real-voice recording reference, voice imitation, and precise lip-sync remain unverified.

## Project documents

- [Skill entry point](video-generation/SKILL.md) · [Changelog](video-generation/CHANGELOG.md)
- [Contributing and packaging](CONTRIBUTING.md) · [Roadmap](docs/roadmap.md)
- [License terms](LICENSE) · [Third-party sources and attribution](video-generation/SOURCES.md)
