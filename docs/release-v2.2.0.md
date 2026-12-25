# muse-video-generation v2.2.0 發布草稿

GitHub Release 標籤為 `v2.2.0`，標題為 `muse-video-generation v2.2.0`。

## 版本說明

- 新增臺灣原住民族語配音：使用者提供族語台詞與語言別，用 `bin/formosan_voice.py` 透過原語會的族語語音合成系統取得語音，再放進影片。涵蓋 16 族。台詞文字會送到該系統；發音須由熟悉該族語的人確認，搭配 Muse 影片的嘴型尚未驗證。
- 新增動工前步驟：先重讀角色完整設定、用一句話寫出影片重點，並核對實際天氣。角色範本補上職業、個性、說話方式與生活環境。這些步驟的效果尚未驗證。
- 新增手機自拍與社群日常感規範：先決定誰拿手機，一支片只做一件事，附模板與檢查重點。伸手自拍只生成過一支，部分有效。
- 新增 `bin/seam_check.py`：比對接續片段的接縫，輸出初步判定與圖條。
- `bin/extract_frames.py` 可用 `--range` 在指定區間密集抽幀，用來區分動態模糊與失真。
- 接續說明更新：實測 10 支中 8 支無縫；影片生成的上限看起來和一般用量分開（只觀察到一次）。依據見 [驗證紀錄](validation.md)。

## 發布附件

- `muse-video-generation-v2.2.0.zip`，包含可放入 Muse workspace 的 `video-generation/`，共 23 個檔案。
- `muse-video-generation-v2.2.0.zip.sha256`，用來核對安裝 ZIP。

## 發布前檢查

1. 本機測試、專案檢查與打包驗證通過。
2. GitHub Actions 通過。
3. 核對 ZIP 與 SHA-256，再以 `v2.2.0` 兩個附件建立 Release。
