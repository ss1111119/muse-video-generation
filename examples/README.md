# 通用使用範例

這些文字可直接在 Muse 提出。需要練習修復時，請使用本機合成測試片。

| 模式 | 提示詞 |
| --- | --- |
| 快速 | 做一支 10 秒、水平 16:9 的短片。清晨公園長椅上有一把素色雨傘，微風吹動樹葉。固定鏡頭，保留環境音，無對白、字幕與品牌標誌。 |
| 電影 | 拍一段 10 秒、水平 4:3 的溫室短片。先以全景建立窗光和葉片位置，再緩慢推向葉尖上的水珠。以窗光為主，保留雨聲，無對白。 |
| 長片 | 規劃約 30 秒的水平 16:9 陶杯製作短片。先列分鏡與每段時長，等我確認再逐段生成。沿用相同陶杯描述與主光方向，拼接後檢查每個接縫。 |
| 修復 | 分析我提供的合成短片，保留原片，另存裁掉片尾停頓的版本。先回報視訊和音軌規格及建議切點。 |

對白提示詞可寫「逐字說出『雨停了。』『我們出發吧。』，自然語速，句間停頓，無字幕」。交付時請逐句聆聽核對。換軌會保留原畫面的嘴型。需要局部重生且景別有落差時，依 [轉場規範](../video-generation/references/transitions.md) 設計符合場景的插入鏡頭，再視節奏搭配 J-Cut／L-Cut。

## 本機合成素材

```text
ffmpeg -n -f lavfi -i testsrc2=size=320x180:rate=24 -f lavfi -i sine=frequency=440:sample_rate=48000 -t 2 -c:v libx264 -pix_fmt yuv420p -c:a aac synthetic.mp4
python video-generation/bin/extract_frames.py synthetic.mp4 3 synthetic
python video-generation/bin/audio_qc.py synthetic.mp4 --json
```
