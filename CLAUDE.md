# muse-video-generation 交接紀錄

最後更新：2026-12-17

## 專案狀態

- GitHub 公開儲存庫：https://github.com/ss1111119/muse-video-generation
- 主要分支：`main`
- 最新推送 commit：`d50aa5f`
- 原始碼 v2.1.0 已公開，GitHub Actions 通過。尚未建立 GitHub Release。
- 專案署名為 `Copyright (c) 2026 ss1111119`，兩筆上游 MIT 署名已保留。
- 專案根目錄 `AGENTS.md` 是使用者目前提供的有效專案規範。維護 Muse Skill 格式與已測試的規則，不把私人角色資料放進 GitHub。

## 已完成驗證

- Windows 本機以 Python 3.13.9、FFmpeg／FFprobe 8.0.1 執行 17 項測試，全部通過。
- GitHub Actions 最新檢查通過，run：https://github.com/ss1111119/muse-video-generation/actions/runs/50007622304
- ZIP 為 `dist/muse-video-generation-v2.1.0.zip`，18 個檔案，SHA-256：

```text
033a01f8359445fecd91c37bd8bd76a588b35510c5f44d4d4e90dd347f064430
```

- 以 Codex CLI 的 Chrome DevTools MCP 登入 Muse，完成本機測試：
  - ZIP 雜湊相符，解壓 18 個檔案。
  - Muse 正式 `workspace/custom-skills/video-generation/` 已有同名目錄，因此沒有覆蓋或讀取該目錄。公開 ZIP 解至獨立測試位置。
  - Muse 的新副聊天室回報獨立路徑上的 SKILL.md `name: video-generation`、skill.yaml 版本 `2.1.0`。這個位置沒有經 Muse 自動 Skill loader 識別，因此**執行時自動載入尚未驗證**。
  - Muse 手動依 ZIP 中的 `references/repair-workflow.md` 呼叫 FFmpeg，把合成 3 秒影片裁成 2 秒新檔，並檢查解碼。原始檔雜湊相同。這證明裁切技術流程可用，不代表 Skill 自動載入。
  - 另以 Muse 內建生成工具送出一支約 10 秒短片的請求。Muse 回報近 7 天影片生成額度已用完，停止生成，沒有產出影片。因此生成流程尚未驗證。

## 私人角色資料

- 本機常用資料夾及下載 ZIP 內尚未找到私人 `characters.md`。
- 已在專案外建立本機角色備份範本：`%LOCALAPPDATA%/muse-video-generation/character-backup/characters.md`。目前內容為空白範本，沒有任何既有角色資料。
- 先前一次盤點確認 Chrome 偵錯服務仍監聽本機 `127.0.0.1:9222`。退出 Chrome DevTools MCP 子程序後並未再次確認是否停止。接手時先確認連線狀態，工作完成後在 Chrome 的 `chrome://inspect/#remote-debugging` 關閉遠端偵錯。

## 待辦

1. 以 CLI 連到目前已登入的 Muse，找出目前正式目錄中的私人角色資料。Muse 檔案庫位置是「影音內容庫」→「系統檔案」；已找到路徑 `/workspace/custom-skills/video-generation/references/characters.md`。
2. 從 Muse 以安全方式下載 `characters.md`，尋找角色原始參考圖及可用的代表影格，放入專案外的本機備份目錄。不讀取其他私人資料。將角色資料抄錄或整理至備份主檔，公開 Git 不要收錄它們。
3. 確認 Muse 對話額度恢復後，使用明確允許公開的合成角色完成一支短片生成測試，記錄時長、解析度、音軌及人工觀看驗收狀態。
4. 如需在新帳號確認角色重現，使用可公開的合成角色、同一段固定描述與同一張參考圖。真人素材留在本機。
5. 整理 Release 附件 ZIP 和 SHA-256。版本仍標為 2.1.0，但 ZIP 隨上傳前更新過 LICENSE 與腳本，GitHub 主分支先前也有同版修訂。若要正式 Release，先決定是否提升版本至 2.1.1 並同步 Skill 標題、skill.yaml、CHANGELOG 及附件，再等維護者確認才建立 Release。
6. GitHub Actions 最新工作流程使用 Node 24 相容的 pinned action SHA。最後一次已知通過紀錄為以上 run URL。

## 工作原則

- 用繁體中文與使用者溝通。
- 私人角色描述、參考圖、錄音及個資不得提交或上傳到公開服務。
- 不要猜造角色設定。由原 Muse 帳號提供的檔案和使用者確認的描述才可用作依據。
- 對影像生成逐項標示「技術成功」、「部分有效」、「人工驗收通過」或「尚未驗證」。
- 尚未取得生成成片或使用者觀看回報前，不宣稱已通過生成品質驗收。
- 不建立另一個公開 Repository、不更改公開版本、不建立 Release，除非使用者明確要求。

## 快速定位

- 安裝包：`dist/muse-video-generation-v2.1.0.zip`
- 安裝包雜湊：`dist/muse-video-generation-v2.1.0.zip.sha256`
- Release 草稿：`docs/release-v2.1.0.md`
- 驗證紀錄：`docs/validation.md`
- 私人角色備份範本：`%LOCALAPPDATA%/muse-video-generation/character-backup/characters.md`