#!/usr/bin/env python3
"""为 CET-6 词库补充 ECDICT 词性义项与词形变化。

数据源：
- 词性义项：ECDICT 精简 SQLite（MIT），来自
  https://hf-mirror.com/datasets/banko3/loop-back/resolve/main/dict_en_zh-CN-v1.sqlite.zip
- 词形变化：lemminflect（构建期工具，运行时不依赖）

用法：
    python tools/build_word_data.py --ecdict path/to/dict_en_zh-CN-v1.sqlite
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from datetime import date
from pathlib import Path

try:
    from lemminflect import getAllInflections
except ImportError:  # pragma: no cover
    getAllInflections = None

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "cet6_words.json"

POS_ORDER = ["n", "v", "vt", "vi", "a", "adv", "prep", "conj", "pron", "num", "art", "aux", "interj", "abbr", "other"]
POS_LABELS = {
    "n": "名词",
    "v": "动词",
    "vt": "及物动词",
    "vi": "不及物动词",
    "a": "形容词",
    "adv": "副词",
    "prep": "介词",
    "conj": "连词",
    "pron": "代词",
    "num": "数词",
    "art": "冠词",
    "aux": "助动词",
    "interj": "感叹词",
    "abbr": "缩写",
    "other": "其他释义",
}
POS_ALIASES = {
    "adj": "a",
    "ad": "adv",
    "inter": "interj",
    "interjection": "interj",
    "preposition": "prep",
    "conjunction": "conj",
    "pronoun": "pron",
}


def normalize_pos(code: str) -> str:
    code = (code or "").strip().lower().rstrip(".")
    return POS_ALIASES.get(code, code or "other")


def parse_translation(text: str) -> list[dict]:
    groups: dict[str, list[str]] = {}
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.match(r"^([A-Za-z]+)\.\s*(.*)$", line)
        if match:
            code = normalize_pos(match.group(1))
            body = match.group(2)
        else:
            code = "other"
            body = line
        meanings = [part.strip() for part in re.split(r"[,，;；]", body) if part.strip()]
        if not meanings:
            continue
        bucket = groups.setdefault(code, [])
        for meaning in meanings:
            if meaning not in bucket:
                bucket.append(meaning)
    ordered = sorted(groups.items(), key=lambda kv: POS_ORDER.index(kv[0]) if kv[0] in POS_ORDER else 99)
    return [
        {"pos": code, "label": POS_LABELS.get(code, code), "meanings": meanings}
        for code, meanings in ordered
    ]


FORM_TAGS = {
    "n": [("NNS", "复数")],
    "v": [("VBZ", "第三人称单数"), ("VBD", "过去式"), ("VBN", "过去分词"), ("VBG", "现在分词")],
    "a": [("JJR", "比较级"), ("JJS", "最高级")],
    "adv": [("RBR", "比较级"), ("RBS", "最高级")],
}
FALLBACK_TAGS = [
    ("VBZ", "第三人称单数"), ("VBD", "过去式"), ("VBN", "过去分词"), ("VBG", "现在分词"),
    ("NNS", "复数"), ("JJR", "比较级"), ("JJS", "最高级"),
]


def build_forms(word: str, pos_codes: set[str]) -> list[dict]:
    if getAllInflections is None:
        return []
    tags = []
    if "n" in pos_codes:
        tags.extend(FORM_TAGS["n"])
    if pos_codes & {"v", "vt", "vi"}:
        tags.extend(FORM_TAGS["v"])
    if pos_codes & {"a", "adj"}:
        tags.extend(FORM_TAGS["a"])
    if pos_codes & {"adv", "ad"}:
        tags.extend(FORM_TAGS["adv"])
    if not tags:
        tags = FALLBACK_TAGS
    try:
        inflections = getAllInflections(word.lower()) or {}
    except Exception:
        return []
    base = word.lower()
    labels_for_form: dict[str, list[str]] = {}
    label_order = {label: idx for idx, (_tag, label) in enumerate(tags)}
    for tag, label in tags:
        for form in inflections.get(tag, ()) or ():
            form = (form or "").strip()
            if not form or form.lower() == base:
                continue
            labels = labels_for_form.setdefault(form, [])
            if label not in labels:
                labels.append(label)
    grouped: dict[str, list[str]] = {}
    grouped_order: dict[str, int] = {}
    for form, labels in labels_for_form.items():
        key = "/".join(labels)
        grouped.setdefault(key, []).append(form)
        grouped_order[key] = min(grouped_order.get(key, 99), label_order.get(labels[0], 99))
    return [
        {"label": label, "values": values}
        for label, values in sorted(grouped.items(), key=lambda kv: grouped_order.get(kv[0], 99))
    ]


def load_ecdict(path: Path) -> dict[str, str]:
    con = sqlite3.connect(path)
    try:
        cols = [row[1] for row in con.execute("PRAGMA table_info(words)")]
        out = {}
        for row in con.execute("SELECT * FROM words"):
            data = dict(zip(cols, row))
            key = (data.get("word") or "").strip().lower()
            if key and key not in out:
                out[key] = data.get("translation") or ""
        return out
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ecdict", required=True, help="ECDICT SQLite 文件路径")
    parser.add_argument("--data", default=str(DATA_PATH), help="词库 JSON 路径")
    parser.add_argument("--out", default="", help="输出路径，默认覆盖 --data")
    args = parser.parse_args()

    data_path = Path(args.data)
    out_path = Path(args.out) if args.out else data_path
    doc = json.loads(data_path.read_text(encoding="utf-8"))
    translations = load_ecdict(Path(args.ecdict))

    missing = []
    with_senses = 0
    with_forms = 0
    for word in doc["words"]:
        text = translations.get(word["word"].strip().lower())
        if text is None:
            missing.append(word["word"])
            senses = []
        else:
            senses = parse_translation(text)
        word["senses"] = senses
        if senses:
            with_senses += 1
        word["forms"] = build_forms(word["word"], {s["pos"] for s in senses})
        if word["forms"]:
            with_forms += 1

    doc.setdefault("meta", {})
    doc["meta"]["senses_source"] = "ECDICT (MIT), via banko3/loop-back SQLite subset"
    doc["meta"]["forms_source"] = "lemminflect"
    doc["meta"]["enriched_at"] = date.today().isoformat()
    doc["meta"]["senses_count"] = with_senses
    doc["meta"]["forms_count"] = with_forms

    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"words={len(doc['words'])} with_senses={with_senses} with_forms={with_forms}")
    print(f"missing_ecdict={len(missing)} {missing[:20]}")
    print(f"written={out_path} bytes={out_path.stat().st_size}")


if __name__ == "__main__":
    main()
