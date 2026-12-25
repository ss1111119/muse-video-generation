# 長片模式：分鏡 → 分段生成 → 拼接 → 驗證

適用 MV、多場景、多鏡頭專案。單段約 10 秒是硬上限；用戶要更長時，
主動給分段拼接方案，不只丟一條 10 秒。流程借鑑
masonmosen/muse-video-prompt-skill（MIT），一致性策略按本工作流實測調整，
見 [../SOURCES.md](../SOURCES.md)。

## 1. 分鏡先行

生成前先出分鏡表給用戶確認，確認後才逐段生成。欄位：

| 鏡號 | 時長 | 景別/運鏡 | 畫面與動作 | 人物/服裝 | 參考圖 | 提示詞要點 | 狀態 |
|---|---|---|---|---|---|---|---|

- 每段 ≤10 秒、2–3 個鏡頭；按敘事節拍拆段，不按等分硬切。
- 分鏡表同時是驗證對照表：交付檢查逐鏡對照，不憑印象。
- 用戶已給完整分鏡（如 SHOT 01–10 腳本）時不重做，直接確認批次
  （每則訊息最多生成 6 支）。

## 2. 分段生成

- 人物核心描述每段**逐字複用**（見 [prompt-template.md](prompt-template.md)），
  角色固定描述整段複製自 characters.md（由 characters.example.md 複製建立）。
- 身份策略（實測優先）：新場景從**原始身份參考圖**重新開始。
  接續是把上一支的專案 `video_id` 傳給影片工具（工具沒有
  `resume_from_snapshot_id`），只用於同一連續場景的延續，且不宣稱它能鎖臉。
  新片通常從上一支最後一格無縫延續（實測 10 支中 8 支），偶爾在同場景
  重開新鏡頭，接上後要檢查接縫（見第 5 節）。
  提示詞開頭不必刻意寫承接動作：提示詞和上一支最後一格衝突時，
  模型會優先延續畫面。一次實驗中連續接續三次後，
  臉看起來較寬、較老，但只有一個角色、一條接續鏈，證據有限；
  跨場景群戲接續更可能整批換人（第三方實測）。
- 單人物比群戲穩；多人物段落降低動作複雜度，預期可能需要重抽。
- 每段生成後立刻抽幀檢查（見第 4 節），不合格的段先重生再往下，
  不要等全片拼完才發現中段換臉。
- 保留每段的原始影片檔與實際送出的提示詞，存同一專案資料夾，
  命名 `<主題>-segN.mp4` / `<主題>-segN-prompt.md`。

## 3. 拼接前相容性檢查

拼接前用 ffprobe 逐段確認，全部一致才可無損拼：

- 影片編碼（codec）、解析度、幀率、像素格式
- 音軌編碼、取樣率、聲道數；有段落無音軌時先補靜音軌或統一轉碼
- 每段時長與總時長

```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,time_base,sample_rate,channels,channel_layout:format=duration \
  -of default=noprint_wrappers=1 seg1.mp4
```

## 4. 拼接

規格與音軌配置相容時，可直接複製串流拼接：

```bash
printf "file 'seg1.mp4'\nfile 'seg2.mp4'\nfile 'seg3.mp4'\n" > concat-list.txt
ffmpeg -n -loglevel error -f concat -safe 1 -i concat-list.txt -c copy full.mp4
```

任一段尺寸/編碼/幀率/音軌不同時，**逐段轉碼**成統一規格的中間檔，
再用 concat 無損拼接。不要把不相容片段直接餵進單一 concat filtergraph，
也不要硬拼（播放器會在接縫出錯）：

```bash
# 例：統一成 1280×720、30 fps。依輸出需求調整這三個值。
vf='scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30'

# 有音軌的片段。以視訊長度為準，音軌較短時補靜音。
ffmpeg -n -loglevel error -i seg1.mp4 -map 0:v:0 -map 0:a:0 \
  -vf "$vf" -af apad -shortest -c:v libx264 -pix_fmt yuv420p \
  -c:a aac -ar 48000 -ac 2 seg1-norm.mp4
ffmpeg -n -loglevel error -i seg2.mp4 -map 0:v:0 -map 0:a:0 \
  -vf "$vf" -af apad -shortest -c:v libx264 -pix_fmt yuv420p \
  -c:a aac -ar 48000 -ac 2 seg2-norm.mp4

# 無音軌的片段。以視訊長度截斷新增的靜音音軌。
ffmpeg -n -loglevel error -i seg3.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo \
  -map 0:v:0 -map 1:a:0 -vf "$vf" -shortest -c:v libx264 -pix_fmt yuv420p \
  -c:a aac -ar 48000 -ac 2 seg3-norm.mp4
printf "file 'seg1-norm.mp4'\nfile 'seg2-norm.mp4'\nfile 'seg3-norm.mp4'\n" > concat-list.txt
ffmpeg -n -loglevel error -f concat -safe 1 -i concat-list.txt -c copy full.mp4
```

- 拼接版為主交付，分段檔保留（用戶可能單看或要求重做某段）。
- 重做單段時只重跑該段（身份從原始參考圖，不從出錯的那一段接續），
  再重新拼接，不動其他段。

## 5. 驗證

- 每段用 [../bin/extract_frames.py](../bin/extract_frames.py) 均勻抽 3–4 幀，
  或手工 ffmpeg 抽幀；對照分鏡表查：人物身份、髮型、服裝、場景、
  自然肌膚、畫幅、招牌/文字亂碼、品牌標誌。
- 接續生成的段落先用 [../bin/seam_check.py](../bin/seam_check.py) 比對上一段
  與新段，再看它輸出的圖條；判定方式見 [qc-acceptance.md](qc-acceptance.md)。
- 全片在每個接縫 ±1 秒各抽一幀：查換臉、服裝跳變、場景斷裂、
  光線突變。
- 交付結論分三欄：**吃進提示詞的** / **偏差的**（含可能原因）/
  **待用戶終驗的**（音訊、口型、動態連貫性——agent 聽不到也看不到
  完整動態，不宣稱已驗證）。狀態標記依
  [qc-acceptance.md](qc-acceptance.md)：技術成功、部分有效、
  人工驗收通過、尚未驗證不可混用。
- 沒抽幀看過的片子不說「沒問題」；沒驗過的細節明說沒驗過。
- 既有影片修復（非新生成長片）改走
  [repair-workflow.md](repair-workflow.md) 與
  [transitions.md](transitions.md)。
