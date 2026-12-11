# 发音音频目录

本目录存放学习页自动朗读用的单词发音，按口音分开放置：

```text
audio/
├─ uk/            # 英音 mp3，文件名 = 小写单词
├─ us/            # 美音 mp3，文件名 = 小写单词
└─ index.json     # 每个词的音频可用情况
```

## 当前覆盖

| 口音 | 文件数 | 大小 |
| --- | ---: | ---: |
| 英音 uk | 1247 / 1253 | 约 24.7 MB |
| 美音 us | 1247 / 1253 | 约 24.6 MB |
| 至少一种口音 | 1249 / 1253 | 合计约 49.3 MB |

以下 4 个词在上游音频库中没有对应录音，播放时会自动跳过、不会报错：

`console`、`irrespective`、`bass`、`passerby`

部分词（如 endeavor、armor、paralyze）通过英式拼写变体匹配到了录音，所以本目录中它们同样可用。

## 来源

- 音频仓库：https://github.com/ismartcoding/endict
- 该仓库的词典数据来自 [ECDICT](https://github.com/skywind3000/ECDICT)（MIT License），并补充了约 8000 个单词的英/美发音文件。
- 下载通道：jsDelivr CDN `https://cdn.jsdelivr.net/gh/ismartcoding/endict@main/audio/`。

> 注意：上游未对音频文件单独标注再分发许可。建议仅用于个人学习；如需公开分发或商用，请先向上游确认授权。

## 重新下载 / 补齐

项目根目录运行：

```bat
python tools/download_audio.py --accent both --workers 16
```

- 已存在且校验通过的 mp3 会自动跳过。
- `--accent uk` 或 `--accent us` 只下载单一口音。
- `--force` 强制重新下载。
- 下载完成后会重写 `index.json`。

## index.json

```json
{
  "source": "https://github.com/ismartcoding/endict",
  "accents": { "uk": { "available": 1247, "total": 1253 }, "us": { ... } },
  "words": { "abandon": { "uk": true, "us": true }, ... }
}
```
