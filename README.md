# muse-video-generation

[English](README.en.md) · [通用範例](examples/README.md) · [驗證紀錄](docs/validation.md)

這套 Muse Skill 以 `video-generation` 載入。快速模式整理提示詞並生成短片，電影模式加入景別、運鏡、焦段、構圖和燈光。長片模式先確認分鏡，再分段生成、拼接與檢查。修復模式先分析既有影片，再選擇剪輯、音訊後製、局部重生或整段重生。

工作流程涵蓋逐字台詞表、FFmpeg 換軌與混音、敘事插入鏡頭及 J-Cut／L-Cut，以及抽幀與音訊品質檢查。預設 10 秒、16:9、有音軌，可指定其他支援畫幅或要求對白。

## 安裝到 Muse

1. 從安裝 ZIP 解壓縮，或直接取用原始碼內的 `video-generation/`。
2. 把整個目錄放入目前 Muse workspace 的 `custom-skills/`。確認 `custom-skills/video-generation/SKILL.md` 與 `skill.yaml` 同層。
3. 在有內建影片生成工具的 Muse 環境，輸入 [通用範例](examples/README.md) 的提示詞。固定角色可複製 [角色範本](video-generation/references/characters.example.md) 為同目錄的 `characters.md`，並將私人素材儲存在版本控制外。

抽幀、接縫和音訊檢查需要 Python 3，以及 `PATH` 上的 FFmpeg 和 FFprobe。接縫檢查需要 FFmpeg 5.1 以上。拼接與後製也需要 FFmpeg 支援所用的編碼器和濾鏡。請在本機磁碟處理可信的媒體，將結果輸出至專用資料夾。

```text
python video-generation/bin/extract_frames.py clip.mp4 4 review
python video-generation/bin/audio_qc.py clip.mp4 --frames 2 --frame-prefix review --json
python video-generation/bin/seam_check.py previous.mp4 next.mp4 seam.png
python video-generation/bin/formosan_voice.py say 萬大泰雅語 "lokah su" voice.wav
python video-generation/bin/formosan_voice.py dub clip.mp4 dubbed.mp4 --line voice.wav 2.0
```

族語配音涵蓋臺灣原住民族 16 族，做法見[族語配音](video-generation/references/formosan-language.md)。`say` 會把台詞文字送到原住民族語言研究發展基金會的語音合成系統，發音須由熟悉該族語的人確認。

音訊檢查會估計聲音能量區間。台詞、發音、嘴型、轉場和完整動態需由使用者觀看及聆聽驗收。真人錄音參考、聲音模仿和精準對嘴尚未驗證。

## 專案文件

- [Skill 入口](video-generation/SKILL.md) · [版本紀錄](video-generation/CHANGELOG.md)
- [開發與打包](CONTRIBUTING.md) · [路線圖](docs/roadmap.md)
- [授權條款](LICENSE) · [第三方來源與署名](video-generation/SOURCES.md)
