"""数据与本地进度存取（全部使用 UTF-8 编码）。"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

import srs

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "cet6_words.json"
PROGRESS_PATH = BASE_DIR / "progress.json"

DEFAULT_SETTINGS = {
    "daily_new": 20,
    "accent": "us",
    "study_scope": "auto",
    "quiz_scope": "all",
}


def load_dataset() -> tuple[dict, list[dict]]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        doc = json.load(f)
    words = [w for w in doc.get("words", []) if w.get("word")]
    return doc.get("meta", {}), words


def empty_progress() -> dict:
    return {
        "version": 1,
        "settings": dict(DEFAULT_SETTINGS),
        "words": {},
        "days": {},
        "daily_words": {},
    }


def load_progress() -> dict:
    prog = empty_progress()
    if PROGRESS_PATH.exists():
        try:
            with open(PROGRESS_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                prog.update(loaded)
        except (OSError, ValueError):
            pass
    prog["settings"] = {**DEFAULT_SETTINGS, **(prog.get("settings") or {})}
    if not isinstance(prog.get("words"), dict):
        prog["words"] = {}
    if not isinstance(prog.get("days"), dict):
        prog["days"] = {}
    if not isinstance(prog.get("daily_words"), dict):
        prog["daily_words"] = {}
    return prog


def save_progress(prog: dict) -> None:
    PROGRESS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PROGRESS_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(prog, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PROGRESS_PATH)


def ensure_record(prog: dict, word: str) -> dict:
    recs = prog["words"]
    rec = recs.get(word)
    if rec is None:
        rec = srs.new_record()
        recs[word] = rec
        return rec
    for key, value in srs.new_record().items():
        rec.setdefault(key, value)
    return rec


def due_words(words: list[dict], prog: dict, today: date | None = None) -> list[dict]:
    today = today or date.today()
    recs = prog["words"]
    out = [w for w in words if srs.is_due(recs.get(w["word"], {}), today)]
    out.sort(key=lambda w: (recs[w["word"]].get("due") or "", w.get("rank") or 0))
    return out


def new_words(words: list[dict], prog: dict) -> list[dict]:
    recs = prog["words"]
    return [w for w in words if int((recs.get(w["word"]) or {}).get("seen", 0) or 0) <= 0]


def favorite_words(words: list[dict], prog: dict) -> list[dict]:
    recs = prog["words"]
    return [w for w in words if (recs.get(w["word"]) or {}).get("fav")]


def words_with_last(words: list[dict], prog: dict, day: date) -> list[dict]:
    key = day.isoformat()
    return [w for w in words if (prog["words"].get(w["word"]) or {}).get("last") == key]


def mark_studied(prog: dict, word: str, day: date | None = None) -> None:
    key = (day or date.today()).isoformat()
    daily = prog.setdefault("daily_words", {})
    listed = daily.setdefault(key, [])
    if word not in listed:
        listed.append(word)


def words_on(prog: dict, words: list[dict], day: date) -> list[dict]:
    listed = prog.get("daily_words", {}).get(day.isoformat())
    if listed:
        wanted = set(listed)
        out = [w for w in words if w["word"] in wanted]
        if out:
            return out
    return words_with_last(words, prog, day)


def today_words(words: list[dict], prog: dict, today: date | None = None) -> list[dict]:
    return words_on(prog, words, today or date.today())


def yesterday_words(words: list[dict], prog: dict, today: date | None = None) -> list[dict]:
    return words_on(prog, words, (today or date.today()) - timedelta(days=1))


def learned_words(words: list[dict], prog: dict) -> list[dict]:
    recs = prog["words"]
    return [w for w in words if int((recs.get(w["word"]) or {}).get("seen", 0) or 0) > 0]


def scope_words(words: list[dict], prog: dict, scope: str, today: date | None = None) -> list[dict]:
    if scope == "today":
        out = today_words(words, prog, today)
    elif scope == "yesterday":
        out = yesterday_words(words, prog, today)
    elif scope == "learned":
        out = learned_words(words, prog)
    else:
        out = list(words)
    out.sort(key=lambda w: w.get("rank") or 0)
    return out


def day_stats(prog: dict, today: date | None = None) -> dict:
    today = today or date.today()
    days = prog["days"]
    key = today.isoformat()
    rec = days.get(key)
    if not isinstance(rec, dict):
        rec = {"new": 0, "review": 0, "correct": 0, "wrong": 0, "hard": 0}
        days[key] = rec
    for k in ("new", "review", "correct", "wrong", "hard"):
        rec.setdefault(k, 0)
    return rec


def update_day(prog: dict, *, new: int = 0, review: int = 0, correct: int = 0, wrong: int = 0, hard: int = 0) -> None:
    rec = day_stats(prog)
    rec["new"] += new
    rec["review"] += review
    rec["correct"] += correct
    rec["wrong"] += wrong
    rec["hard"] += hard


def streak(prog: dict, today: date | None = None) -> int:
    today = today or date.today()
    days = prog["days"]

    def active(d: date) -> bool:
        rec = days.get(d.isoformat())
        return bool(rec and (int(rec.get("new", 0)) + int(rec.get("review", 0))) > 0)

    d = today
    if not active(d):
        d = today - timedelta(days=1)
    count = 0
    while active(d):
        count += 1
        d -= timedelta(days=1)
    return count


def summary(words: list[dict], prog: dict, today: date | None = None) -> dict:
    today = today or date.today()
    recs = prog["words"]
    learned = sum(1 for w in words if int((recs.get(w["word"]) or {}).get("seen", 0) or 0) > 0)
    favorites = sum(1 for w in words if (recs.get(w["word"]) or {}).get("fav"))
    correct = sum(int((recs.get(w["word"]) or {}).get("correct", 0) or 0) for w in words)
    wrong = sum(int((recs.get(w["word"]) or {}).get("wrong", 0) or 0) for w in words)
    hard = sum(int((recs.get(w["word"]) or {}).get("hard", 0) or 0) for w in words)
    day = day_stats(prog, today)
    return {
        "total": len(words),
        "learned": learned,
        "due": len(due_words(words, prog, today)),
        "favorites": favorites,
        "correct": correct,
        "wrong": wrong,
        "hard": hard,
        "accuracy": (correct / (correct + wrong) * 100) if (correct + wrong) else 0.0,
        "today_new": int(day.get("new", 0)),
        "today_review": int(day.get("review", 0)),
        "today_hard": int(day.get("hard", 0)),
        "streak": streak(prog, today),
    }
