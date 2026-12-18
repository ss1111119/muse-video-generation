# muse-video-generation v2.1.1 發布草稿

GitHub Release 標籤為 `v2.1.1`，標題為 `muse-video-generation v2.1.1`。

## 版本說明

- 新增 `bin/compare_sheet.py`：把身份參考圖和影片均勻抽出的影格排成一張並排對照圖，依臉型、眼睛、鼻子與嘴、髮型、年齡感逐項目視比對。腳本只做縮放與排版，不做人臉偵測或辨識；目視比對只作輔助，最後由使用者判定。
- `qc-acceptance.md` 與 `SKILL.md` 加入並排對照的流程與使用時機。
- 首次在 Muse 以虛構角色完成一支純文字生成短片，規格核對與人工觀看驗收通過。範圍與限制見 [驗證紀錄](validation.md)。
- v2.1.0 的功能與限制不變：快速、電影、長片與修復／剪輯工作流程，六段式提示詞模板，對白與音訊後製，抽幀與音訊 QC。真人錄音參考、聲音模仿和精準對嘴仍未驗證。安裝方式見 [README](../README.md)。

## 發布附件

- `muse-video-generation-v2.1.1.zip`，包含可放入 Muse workspace 的 `video-generation/`，共 19 個檔案。
- `muse-video-generation-v2.1.1.zip.sha256`，用來核對安裝 ZIP。

## 發布前檢查

1. 本機測試、專案檢查與打包驗證通過。
2. GitHub Actions 通過。
3. 核對 ZIP 與 SHA-256，再以 `v2.1.1` 兩個附件建立 Release。
