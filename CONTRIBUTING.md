# 貢獻指南

從專案根目錄執行。開發環境需要 Python 3.11 以上及可由 `PATH` 執行的 FFmpeg、FFprobe。整合測試需要 `libx264`、`mpeg4`、AAC、`subtitles` 濾鏡與可用的英文字型。

```text
python -m pip install -r requirements-dev.txt
python tests/check_project.py
python -m compileall -q video-generation/bin tests
python -m unittest discover -s tests -v
python tests/package_skill.py
```

`python tests/check_project.py --external` 可額外檢查已列入檢查清單的公開上游文件。提供重現步驟、預期與實際結果、工具版本和驗證狀態。公開回報前，移除私人檔名、路徑、角色設定、素材、憑證和個人資料。

修改提示詞規則時附上實測證據與適用範圍。工具介面調整需說明 Muse 相容性。涉及生成品質的結果依 [驗證紀錄](docs/validation.md) 逐項標記。

## 打包

打包指令使用明確檔案清單，在 `dist/` 產生安裝 ZIP 和 SHA-256。它會檢查 CRC、逐檔比對解壓後的內容，並驗證安裝包內的文件連結。發布前依 [v2.1.1 發布草稿](docs/release-v2.1.1.md) 檢查。
