# 词库说明

`cet6_words.json` 由 [exam-data/CETVocabulary](https://github.com/exam-data/CETVocabulary) 的
`cet_full_list.json` 筛选生成：保留《全国大学英语四、六级考试大纲（2016 年修订版）》
中 `六级` 字段为 `★` 的词条，共 **1253** 个，按原词频顺序排列。

每个词条还补充了按词性分组的中文义项（`senses`）和词形变化（`forms`）：

- 词性义项来自 [ECDICT](https://github.com/skywind3000/ECDICT)（MIT），经 `banko3/loop-back` 的精简 SQLite 提取，覆盖 1252/1253 个词。
- 词形变化由 `lemminflect` 在构建期生成，覆盖 1042/1253 个词（复数、过去式、过去分词、现在分词、比较级、最高级等）。
- 仅 `deregulate` 在 ECDICT 中没有条目，界面会回退显示官方释义。

## 结构

```json
{
  "meta": {
    "name": "CET-6 六级新增词汇",
    "count": 1253,
    "source": "https://github.com/exam-data/CETVocabulary",
    "source_file": "cet_full_list.json",
    "license": "CC BY-NC-SA 4.0 (仅限非商业使用)"
  },
  "words": [
    {
      "word": "appropriate",
      "ipa": "/əˈprəupriət/",
      "definition": "恰当的",
      "variant": "",
      "category": "通用形容词(性质状态杂项)",
      "cefr": "A2",
      "sentence": "A pressure-sensitive mat would be more appropriate to limit the surveyed area.",
      "sentence_cn": "压力感应垫会更适合用于限定调查区域。",
      "sentence_src": "真题 2024英语一·cloze·第20题·完形原句（按答案还原）",
      "frequency": 145,
      "rank": 936,
      "nawl": false,
      "c1c2": false,
      "senses": [
        { "pos": "a", "label": "形容词", "meanings": ["适当的"] }
      ],
      "forms": []
    }
  ]
}
```

| 字段 | 含义 |
| --- | --- |
| `word` | 单词 |
| `ipa` | 英式音标 |
| `definition` | 中文释义 |
| `variant` | 其他拼写，可能为空 |
| `category` | 语义分类 |
| `cefr` | CEFR 等级，可能为空 |
| `sentence` / `sentence_cn` | 例句与中文翻译 |
| `sentence_src` | 例句出处 |
| `frequency` | 试卷语料词频 |
| `rank` | 在原始完整词表中的序号 |
| `nawl` / `c1c2` | 学术词汇 / 高级词汇标记 |
| `senses` | 按词性分组的中文义项：`pos` 词性代码、`label` 中文词性、`meanings` 义项列表 |
| `forms` | 词形变化：`label` 说明、`values` 形式列表（如复数、过去式、比较级） |

`pos` 代码：`n` 名词、`v` 动词、`vt` 及物动词、`vi` 不及物动词、`a` 形容词、
`adv` 副词、`prep` 介词、`conj` 连词、`pron` 代词、`num` 数词、`art` 冠词、
`interj` 感叹词、`other` 其他。

## 许可

词库数据按 **CC BY-NC-SA 4.0** 共享，**仅限非商业用途**。
如需商用，请勿使用本词库，或自行联系上游仓库确认授权。

- 上游仓库：https://github.com/exam-data/CETVocabulary
- 许可协议：https://creativecommons.org/licenses/by-nc-sa/4.0/

词性义项数据来自 ECDICT（MIT License，https://github.com/skywind3000/ECDICT）；
构建时使用 `lemminflect` 生成词形变化，运行时不依赖该库。
