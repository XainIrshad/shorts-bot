"""Keeps every story ever made so new ones are never repeats."""
import difflib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "history.json"

STOP = set("""a an the and or but of to in on at for with from by is was were be been it its this that
he she they his her their them i you we my your our as so if then than into out up down over just
not no all one who what when where why how about after before while very can could would will""".split())


def load() -> dict:
    if PATH.exists():
        return json.loads(PATH.read_text(encoding="utf-8"))
    return {"stories": []}


def save(data: dict) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _words(text: str) -> set:
    return {w for w in re.findall(r"[a-z']+", text.lower()) if w not in STOP and len(w) > 2}


def similarity(a: str, b: str) -> float:
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


def is_too_similar(story: dict, data: dict, threshold: float) -> str | None:
    """Returns a reason string if the story repeats an old one, else None."""
    title = story["title"].lower()
    text = story["premise"] + " " + story["narration"]
    for old in data["stories"]:
        if difflib.SequenceMatcher(None, title, old["title"].lower()).ratio() > 0.8:
            return f"title too close to '{old['title']}'"
        if similarity(text, old["premise"] + " " + old.get("narration", "")) > threshold:
            return f"plot too close to '{old['title']}'"
    return None


def used_seed_keys(data: dict) -> set:
    return {s.get("seed_key") for s in data["stories"]}


def add(data: dict, story: dict, seed_key: str, video_id: str | None) -> None:
    data["stories"].append({
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "title": story["title"],
        "premise": story["premise"],
        "narration": story["narration"],
        "seed_key": seed_key,
        "youtube_id": video_id,
    })
