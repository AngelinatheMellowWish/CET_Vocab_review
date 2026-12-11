# CET-6 六级词汇复习 / CET-6 Vocabulary Review

离线桌面背单词软件，专注《全国大学英语四、六级考试大纲（2016 年修订版）》中的 **1253 个六级新增词**。
An offline desktop app for the **1,253 CET-6 new words** in the 2016 national syllabus.

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.8%2B-3776AB">
  <img alt="Tkinter" src="https://img.shields.io/badge/GUI-Tkinter-informational">
  <img alt="Code licence" src="https://img.shields.io/badge/code-MIT-blue">
  <img alt="Data licence" src="https://img.shields.io/badge/data-CC%20BY--NC--SA%204.0-lightgrey">
</p>

---

## 中文

### 功能

- **闪卡学习**：正面单词与音标，翻面看释义、真题例句和翻译。
- **自动发音**：出现新卡片自动朗读，支持英音 / 美音切换与重播，全部离线。
- **间隔重复（SRS）**：按「不认识 / 模糊 / 认识」安排复习。
- **选择题测验**：四选一，即时判对错并统计正确率。
- **生词本**：收藏单词并单独复习。
- **学习统计**：已学、待复习、连续天数、正确率、近 7 天图表。
- **进度管理**：导出 / 导入 / 重置。

### 快速开始

```bash
git clone https://github.com/AngelinatheMellowWish/CET_Vocab_review.git
cd CET_Vocab_review
python app.py
```

也可以直接双击 `启动背单词.bat`（或 ASCII 文件名 `start.bat`）。

- 需要 Windows 10/11 和 Python 3（官方安装包自带 Tkinter）。
- 不需要 `pip install` 任何依赖。
- 仓库内已包含压缩后的发音音频（32 kbps 单声道），克隆后即可离线使用。
- 也可以下载 [Releases](https://github.com/AngelinatheMellowWish/CET_Vocab_review/releases) 中的完整 zip 包。

### 快捷键

| 场景 | 按键 |
| --- | --- |
| 闪卡翻面 | `空格` 或点击卡片 |
| 学习页下一张 | `回车`（自动朗读） |
| 评分 | `1` 不认识 · `2` 模糊 · `3` 认识 |
| 测验选项 | `1` `2` `3` `4` |
| 测验下一题 | `回车` |
| 切换英/美音 | 学习页右上角「发音：美音 / 英音」 |

### 发音

- 1249 / 1253 个词至少有一种口音；`console`、`irrespective`、`bass`、`passerby` 无录音，播放时静默跳过。
- 仓库内音频为 32 kbps 单声道（约 10.4 MB）。如需原始音质（约 169 kbps），运行：

```bash
python tools/download_audio.py --accent both --workers 16
```

### 项目结构

```text
CET_Vocab_review/
├─ app.py                # Tkinter 界面与主流程
├─ audio.py              # Windows MCI 发音播放
├─ srs.py                # 简化 SM-2 间隔重复
├─ store.py              # 词库读取、进度、统计
├─ tools/
│  └─ download_audio.py  # 批量下载英/美发音
├─ data/
│  ├─ cet6_words.json    # 1253 个六级新增词
│  └─ README.md          # 词库字段说明
├─ audio/
│  ├─ uk/  us/           # 发音 mp3
│  ├─ index.json         # 音频可用性清单
│  └─ README.md          # 音频来源与覆盖
├─ 启动背单词.bat / start.bat
├─ README.md
├─ LICENSE               # MIT（仅代码）
└─ NOTICE                # 第三方数据与音频说明
```

### 数据与许可

- **代码**：MIT，见 [LICENSE](LICENSE)。
- **词库**：筛选自 [exam-data/CETVocabulary](https://github.com/exam-data/CETVocabulary)，基于官方大纲，**CC BY-NC-SA 4.0，仅限非商业使用**。
- **发音**：来自 [ismartcoding/endict](https://github.com/ismartcoding/endict)（基于 ECDICT）。上游未单独声明音频再分发许可，建议仅个人学习使用。
- **例句**：来源为公开真题、新闻与语料，版权归各自来源所有。

完整说明见 [NOTICE](NOTICE)。

### 隐私

本仓库不含任何个人学习数据。`progress.json`、导出进度文件、开发工作记录均未提交，并已加入 `.gitignore`。运行后进度只保存在本地程序目录。

---

## English

### Features

- **Flashcards**: word and IPA on the front; definition, exam example and translation on the back.
- **Auto pronunciation**: each new card plays automatically, with UK/US accent switching and replay, fully offline.
- **Spaced repetition (SRS)**: schedule reviews with Again / Hard / Good.
- **Multiple-choice quiz**: pick the correct definition and track accuracy.
- **Favorites**: star words and review them separately.
- **Statistics**: learned, due, streak, accuracy and a 7-day chart.
- **Progress**: export, import and reset.

### Quick start

```bash
git clone https://github.com/AngelinatheMellowWish/CET_Vocab_review.git
cd CET_Vocab_review
python app.py
```

Or double-click `启动背单词.bat` (or the ASCII-named `start.bat`).

- Requires Windows 10/11 and Python 3 (the official installer includes Tkinter).
- No `pip install` required.
- A size-optimised pronunciation set (32 kbps mono) is bundled, so it works offline right after cloning.
- You can also download the full zip from [Releases](https://github.com/AngelinatheMellowWish/CET_Vocab_review/releases).

### Shortcuts

| Action | Key |
| --- | --- |
| Flip card | `Space` or click the card |
| Next card | `Enter` (plays pronunciation) |
| Grade | `1` Again · `2` Hard · `3` Good |
| Quiz option | `1` `2` `3` `4` |
| Next question | `Enter` |
| Switch accent | “发音：美音 / 英音” in the top-right corner |

### Audio

- 1,249 of 1,253 words have at least one accent; `console`, `irrespective`, `bass` and `passerby` have no recording and are skipped silently.
- Bundled audio is re-encoded to 32 kbps mono (about 10.4 MB). To fetch the original quality (about 169 kbps), run:

```bash
python tools/download_audio.py --accent both --workers 16
```

### Project layout

```text
CET_Vocab_review/
├─ app.py                # Tkinter UI and main flow
├─ audio.py              # Windows MCI playback
├─ srs.py                # Simplified SM-2 scheduler
├─ store.py              # Dataset, progress and statistics
├─ tools/
│  └─ download_audio.py  # Batch download UK/US audio
├─ data/
│  ├─ cet6_words.json    # 1,253 CET-6 words
│  └─ README.md          # Dataset fields
├─ audio/
│  ├─ uk/  us/           # Pronunciation mp3
│  ├─ index.json         # Audio availability index
│  └─ README.md          # Audio source and coverage
├─ 启动背单词.bat / start.bat
├─ README.md
├─ LICENSE               # MIT (code only)
└─ NOTICE                # Third-party data and audio
```

### Data & licences

- **Code**: MIT, see [LICENSE](LICENSE).
- **Vocabulary**: filtered from [exam-data/CETVocabulary](https://github.com/exam-data/CETVocabulary), based on the official syllabus, **CC BY-NC-SA 4.0, non-commercial use only**.
- **Audio**: from [ismartcoding/endict](https://github.com/ismartcoding/endict) (based on ECDICT). The upstream repository does not state a separate redistribution licence for the audio; personal study use is recommended.
- **Example sentences**: sourced from public exam papers, news and corpora; copyright remains with their original sources.

See [NOTICE](NOTICE) for details.

### Privacy

This repository contains no personal study data. `progress.json`, exported progress files and the development work log are not committed and are listed in `.gitignore`. Progress is stored locally only.
