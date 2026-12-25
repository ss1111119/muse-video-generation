# Video Generation Skill v2.2.0

把此 `video-generation/` 目錄完整放入目前 Muse workspace 的 `custom-skills/`。確認 `SKILL.md` 和 `skill.yaml` 同層，並使用有內建影片生成工具的 Muse 環境。

Copy this entire `video-generation/` directory into `custom-skills/` in your Muse workspace. Keep `SKILL.md` and `skill.yaml` side by side and use a Muse workspace with the built-in video generation tool available.

- [Skill 入口 / Skill entry point](SKILL.md)
- [手機自拍與社群日常感 / Phone-selfie look](references/phone-selfie.md)
- [臺灣原住民族語配音 / Taiwanese indigenous-language dubbing](references/formosan-language.md)
- [品質檢查與人工驗收 / QC and human acceptance](references/qc-acceptance.md)
- [角色範本 / Optional character template](references/characters.example.md)
- [版本紀錄 / Changelog](CHANGELOG.md)
- [授權 / License](LICENSE) · [來源 / Sources](SOURCES.md)

抽幀、接縫與音訊檢查需要 Python 3、FFmpeg 及 FFprobe。真人錄音參考、聲音模仿和精準對嘴尚未驗證。

Frame extraction, seam checks and audio QC require Python 3, FFmpeg, and FFprobe. Real-voice recording reference, voice imitation, and precise lip-sync remain unverified.
