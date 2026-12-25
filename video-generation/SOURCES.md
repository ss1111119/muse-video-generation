# 第三方來源與授權 / Third-party sources

v2.0 起吸收 masonmosen 與 LuoJiangYong 兩個開源 Skill 的方法，皆為 MIT 授權。只取技術與流程概念
並改寫；未整包複製其文件，未採用其對 agent 行為的指示（回覆語言、
對白預設、提示詞定稿方式），未接入其下游外部付費模型。

## masonmosen/muse-video-prompt-skill

- 來源與版本：[masonmosen/muse-video-prompt-skill（e184502，2026-12-02）](https://github.com/masonmosen/muse-video-prompt-skill/tree/e184502501b0c2599117d5b6d1540797922c9792)
- [該版本的 MIT License](https://raw.githubusercontent.com/masonmosen/muse-video-prompt-skill/e184502501b0c2599117d5b6d1540797922c9792/LICENSE)
  署名為 `Copyright (c) 2026 Mason Mosen`。
- 吸收：六段式提示詞模板欄位與 POV/口播/多段變體
  （references/prompt-template.md）、分段拼接與接縫驗證流程
  （references/stitch-workflow.md）、抽幀腳本概念
  （bin/extract_frames.py，改編並加參數檢查）、
  人物描述逐字複用、參考圖 ASCII 檔名、強約束獨立成段、
  snapshot 接續不能鎖臉的實測結論。
- 未採用：特定回覆語言與對白口音預設、提示詞定稿原樣不改、
  第三方付費鎖臉模型升級路徑、其上游/下游專屬 skills。

## LuoJiangYong/muse-video-skill

- 來源與版本：[LuoJiangYong/muse-video-skill（v0.37.3／5eca3a0，2026-12-09）](https://github.com/LuoJiangYong/muse-video-skill/tree/5eca3a098a2bd25d989cdd3ffe614380c724b999)
- [該版本的 MIT License](https://raw.githubusercontent.com/LuoJiangYong/muse-video-skill/5eca3a098a2bd25d989cdd3ffe614380c724b999/LICENSE)
  署名為 `Copyright (c) 2026 Jiang Yong Luo`。
- 吸收：DP 攝影指導的景別/運鏡/焦段/構圖/燈光詞彙與決策紀律
  （references/cinematic.md）、分鏡 panel 欄位與先分鏡後生成的
  品質門概念（references/stitch-workflow.md 第 1 節）、
  參考圖優於文字重述的紀律。
- 未採用：多階段虛擬劇組管線、案例庫、匯出/編譯腳本、
  外部付費模型的編譯器與 API 呼叫流程、內建工具不支援的
  一致性技術（IP-Adapter/FaceID/LoRA/ControlNet）。

## nanbada/muse-creative-skills（僅參考概念）

- 來源與版本：[nanbada/muse-creative-skills（5560927，2026-11-27）](https://github.com/nanbada/muse-creative-skills/tree/5560927b10713f28deca96ec86a4f2095177331d)
- [該版本的 MIT License](https://raw.githubusercontent.com/nanbada/muse-creative-skills/5560927b10713f28deca96ec86a4f2095177331d/LICENSE)
  署名為 `Copyright (c) 2026 nanbada`。
- 參考：以手晃、短暫失焦、曝光飄移等不完美呈現手機感的概念，
  以及 AI 人物保留標示的原則（references/phone-selfie.md）。
  文字與模板自行撰寫，未複製其提示詞區塊。

## 實測經驗

角色一致性、原始參考圖重啟、自然肌膚、身份/姿勢參考分離、
逐幀提示詞濃縮、畫幅顯式聲明、失敗處理等規則來自實際生成經驗，
與第三方通用規則衝突時以實測為準，衝突處理記錄於 [CHANGELOG.md](CHANGELOG.md)。

v2.1.0 新增內容來自本工作流自己的實驗與人工判定，
未新增第三方來源：對白鎖定與純文字台詞邊界（部分有效）、
FFmpeg 音訊後製（技術成功，環境音同軌不可完整分離）、
局部修復／整段重生與轉場實驗（直接拼接轉場經人工觀看
判定未通過，經驗改寫為通用案例）、防失真規範
（單次對照部分有效）、半自動音訊 QC（只估計區間）。
真人錄音參考、聲音模仿及精準對嘴尚未驗證。

## 原住民族語言研究發展基金會：族語語音合成系統（外部服務）

- 服務：[族語語音合成系統](https://ai-labs.ilrdf.org.tw/hnang-kari-ai-asi-sluhay/)
- `bin/formosan_voice.py` 呼叫其公開 API。本專案未收錄該系統的程式碼、
  模型、語料或合成音檔，與該基金會沒有合作或背書關係。
