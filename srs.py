"""简化版 SM-2 间隔重复调度。

档位: again(不认识) / hard(模糊) / good(认识) / easy(简单)
每个词条记录字段: ease, interval, reps, lapses, due, last, ...
"""

from __future__ import annotations

from datetime import date, timedelta

DEFAULT_EASE = 2.5
EASE_MIN = 1.3
EASE_MAX = 3.5
GRADES = ("again", "hard", "good", "easy")


def new_record() -> dict:
    return {
        "ease": DEFAULT_EASE,
        "interval": 0,
        "reps": 0,
        "lapses": 0,
        "due": None,
        "last": None,
        "fav": False,
        "correct": 0,
        "wrong": 0,
        "hard": 0,
        "seen": 0,
    }


def is_due(rec: dict, today: date | None = None) -> bool:
    if not rec:
        return False
    if int(rec.get("seen", 0) or 0) <= 0:
        return False
    due = rec.get("due")
    if not due:
        return True
    try:
        return date.fromisoformat(due) <= (today or date.today())
    except ValueError:
        return True


def review(rec: dict, grade: str, today: date | None = None) -> dict:
    if grade not in GRADES:
        raise ValueError(f"unknown grade: {grade!r}")
    today = today or date.today()

    ease = float(rec.get("ease", DEFAULT_EASE) or DEFAULT_EASE)
    interval = int(rec.get("interval", 0) or 0)
    reps = int(rec.get("reps", 0) or 0)
    lapses = int(rec.get("lapses", 0) or 0)

    if grade == "again":
        reps = 0
        interval = 0
        lapses += 1
        ease = max(EASE_MIN, ease - 0.20)
    elif grade == "hard":
        interval = max(1, round(interval * 1.2)) if interval else 1
        reps += 1
        ease = max(EASE_MIN, ease - 0.15)
    elif grade == "good":
        if reps <= 0:
            interval = 1
        elif reps == 1:
            interval = 3
        else:
            interval = max(1, round(interval * ease))
        reps += 1
    else:  # easy
        base = interval if interval > 0 else 1
        interval = max(1, round(base * ease * 1.3))
        reps += 1
        ease = min(EASE_MAX, ease + 0.15)

    rec["ease"] = round(ease, 3)
    rec["interval"] = interval
    rec["reps"] = reps
    rec["lapses"] = lapses
    rec["due"] = (today + timedelta(days=interval)).isoformat()
    rec["last"] = today.isoformat()
    rec["seen"] = int(rec.get("seen", 0) or 0) + 1
    return rec
