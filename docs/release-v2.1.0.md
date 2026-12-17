# muse-video-generation v2.1.0 發布草稿

建議 GitHub Release 標籤為 `v2.1.0`，標題為 `muse-video-generation v2.1.0`。此份草稿供本地審閱。

## 版本說明

- 提供 Muse 快速、電影、長片與修復／剪輯工作流程，以及六段式提示詞模板。
- 對白可使用逐字台詞表。FFmpeg 後製涵蓋換軌、對齊、混音、響度與字幕。
- 局部修復可依畫面及節奏使用敘事插入鏡頭、J-Cut 和 L-Cut。
- 抽幀和音訊 QC 協助定位問題。對白、發音、逐音節嘴型、環境音和轉場仍以觀看及聆聽驗收為準。真人錄音參考、聲音模仿和精準對嘴尚未驗證。
- 安裝方式及條件見 [README](../README.md)，證據與限制見 [驗證紀錄](validation.md)。

## 發布附件

- `muse-video-generation-v2.1.0.zip`，包含可放入 Muse workspace 的 `video-generation/`。
- `muse-video-generation-v2.1.0.zip.sha256`，用來核對安裝 ZIP。

## 維護者確認

1. 確認 Release 發布範圍，並核對 ZIP 內的專案與上游版權聲明。
2. 從安裝 ZIP 在目標 Muse workspace 試載入，使用通用提示詞做生成及修復入口的冒煙測試。
3. 確認準備公開的原始碼範圍為本專案目錄，檢視檔案清單及去識別結果。
4. 確認 GitHub Actions 通過，核對 ZIP 與 SHA-256，再以 `v2.1.0` 兩個附件建立 Release。
