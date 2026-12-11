#!/usr/bin/env python3
"""下载 CET-6 单词的英/美发音 mp3。

来源：https://github.com/ismartcoding/endict （ECDICT 词典音频）
通道：jsDelivr CDN（国内访问较快）
用法：
    python tools/download_audio.py --accent both --workers 12
    python tools/download_audio.py --limit 10 --force
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "cet6_words.json"
AUDIO_DIR = BASE_DIR / "audio"
CDN = "https://cdn.jsdelivr.net/gh/ismartcoding/endict@main/audio/{accent}/{name}.mp3"
ACCENTS = ("uk", "us")
USER_AGENT = "cet6-audio-downloader/1.0"
VARIANT_MAP = {
    "endeavor": ("endeavour",),
    "cliche": ("cliché",),
    "armor": ("armour",),
    "rigor": ("rigour",),
    "glamor": ("glamour",),
    "paralyze": ("paralyse",),
    "distill": ("distil",),
    "passerby": ("passer-by", "passer by"),
    "skeptic": ("sceptic",),
    "maneuver": ("manoeuvre",),
}


def is_mp3(path: Path) -> bool:
    try:
        if not path.exists() or path.stat().st_size < 500:
            return False
        with open(path, "rb") as f:
            head = f.read(3)
        return head == b"ID3" or (len(head) >= 1 and head[0] == 0xFF)
    except OSError:
        return False


def candidates(word: str) -> list[str]:
    options = [word, word.lower(), word.replace(" ", "_").lower()]
    options.extend(VARIANT_MAP.get(word.lower(), ()))
    out = []
    for cand in options:
        if cand and cand not in out:
            out.append(cand)
    return out


def fetch(url: str, dest: Path, retries: int = 3) -> bool:
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            if len(data) < 500:
                return False
            if not (data[:3] == b"ID3" or data[0] == 0xFF):
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            return True
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="下载 CET-6 单词发音")
    parser.add_argument("--accent", choices=ACCENTS + ("both",), default="both")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--limit", type=int, default=0, help="只处理前 N 个词，用于测试")
    parser.add_argument("--force", action="store_true", help="重新下载已存在的文件")
    args = parser.parse_args()

    doc = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    words = [w["word"] for w in doc["words"]]
    if args.limit:
        words = words[: args.limit]
    accents = ACCENTS if args.accent == "both" else (args.accent,)

    index: dict[str, dict[str, bool]] = {a: {} for a in accents}
    tasks = []
    for accent in accents:
        for word in words:
            dest = AUDIO_DIR / accent / f"{word.lower()}.mp3"
            if is_mp3(dest):
                index[accent][word] = True
            elif args.force or not dest.exists():
                tasks.append((accent, word, dest))

    print(f"words={len(words)} accents={accents} pending={len(tasks)}")

    def work(task):
        accent, word, dest = task
        for cand in candidates(word):
            name = urllib.parse.quote(cand, safe="'-")
            if fetch(CDN.format(accent=accent, name=name), dest):
                return accent, word, True
        return accent, word, False

    done = 0
    if tasks:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(work, t) for t in tasks]
            for fut in as_completed(futures):
                accent, word, ok = fut.result()
                index[accent][word] = ok
                done += 1
                if done % 100 == 0:
                    print(f"  progress {done}/{len(tasks)}")

    per_word = {}
    for word in words:
        per_word[word] = {a: bool(index[a].get(word)) for a in accents}
    manifest = {
        "source": "https://github.com/ismartcoding/endict",
        "cdn": "https://cdn.jsdelivr.net/gh/ismartcoding/endict@main/audio/",
        "note": "ECDICT 词典发音，英式/美式 mp3；许可未单独标注，仅供个人学习使用。",
        "accents": {
            a: {"available": sum(1 for w in words if per_word[w][a]), "total": len(words)}
            for a in accents
        },
        "words": per_word,
    }
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    (AUDIO_DIR / "index.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    for a in accents:
        count = manifest["accents"][a]["available"]
        print(f"{a}: {count}/{len(words)}")
    both = sum(1 for w in words if all(per_word[w][a] for a in accents)) if len(accents) > 1 else 0
    if len(accents) > 1:
        print(f"both: {both}/{len(words)}")
    missing = [w for w in words if not any(per_word[w][a] for a in accents)]
    print(f"missing_all: {len(missing)}")
    if missing:
        print("missing_sample:", " ".join(missing[:40]))


if __name__ == "__main__":
    main()
