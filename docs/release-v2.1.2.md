# muse-video-generation v2.1.2 發布草稿

GitHub Release 標籤為 `v2.1.2`，標題為 `muse-video-generation v2.1.2`。

## 版本說明

- 修正影片接續說明：Muse 影片工具沒有 `resume_from_snapshot_id`，接續是把上一支的專案 `video_id` 傳給影片工具。`SKILL.md` 與 `references/stitch-workflow.md` 同步修改。
- 註明接續可能從上一支最後一格無縫延續，也可能在同場景重開新鏡頭，接上後要比對接縫影格。
- 「接續會讓臉逐輪變寬變老」改寫為證據有限的觀察，仍建議新場景從原始參考圖重來。依據見 [驗證紀錄](validation.md) 的實驗 02。
- 其他功能與限制和 v2.1.1 相同。

## 發布附件

- `muse-video-generation-v2.1.2.zip`，包含可放入 Muse workspace 的 `video-generation/`，共 19 個檔案。
- `muse-video-generation-v2.1.2.zip.sha256`，用來核對安裝 ZIP。

## 發布前檢查

1. 本機測試、專案檢查與打包驗證通過。
2. GitHub Actions 通過。
3. 核對 ZIP 與 SHA-256，再以 `v2.1.2` 兩個附件建立 Release。
