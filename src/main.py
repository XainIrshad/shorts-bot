"""Full pipeline: unique story -> voice -> pictures -> captions -> video -> YouTube upload.

  python src/main.py              make + upload (uploads only if YouTube secrets are set)
  python src/main.py --no-upload  make the video only
  python src/main.py --offline    test the video building with no internet (placeholder story/art/silence)
"""
import argparse
import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import captions, history, images, seeds, story as story_mod, uploader, video, voice  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SAMPLE = {
    "title": "The Lighthouse Kept Ringing",
    "premise": "A keeper answers a phone that shouldn't work and saves a ship from 1952.",
    "character_look": "old man with a grey beard and a yellow raincoat",
    "description": "A phone rings in a lighthouse that has had no line for 70 years.",
    "tags": ["story", "mystery", "lighthouse"],
    "scenes": [
        {"text": "The phone in the lighthouse hadn't been connected since 1952. Tonight, it rang.",
         "image_prompt": "old rotary phone glowing in a dark lighthouse"},
        {"text": "Elias stared at it. Rain hammered the glass. He picked it up anyway.",
         "image_prompt": "old keeper holding a phone, storm outside"},
        {"text": "A young voice screamed: the light is out, we're going to hit the rocks!",
         "image_prompt": "ship in a storm near rocks at night"},
        {"text": "Elias looked up. The lamp above him was burning bright. Then he understood.",
         "image_prompt": "lighthouse lamp shining through storm"},
        {"text": "He climbed the stairs and swung the beam toward the old shipping lane, just in case.",
         "image_prompt": "keeper turning a giant lighthouse lens"},
        {"text": "The next morning he found the logbook from 1952. One entry: ship saved, strange light at midnight.",
         "image_prompt": "old logbook open on a wooden desk, morning light"},
    ],
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def make_story(cfg: dict, data: dict, offline: bool) -> tuple[dict, dict]:
    if offline:
        s = dict(SAMPLE)
        s["narration"] = " ".join(x["text"] for x in s["scenes"])
        return s, seeds.pick()
    used = history.used_seed_keys(data)
    last_err = None
    for attempt in range(cfg["max_story_attempts"]):
        seed = seeds.pick()
        while seeds.key(seed) in used:
            seed = seeds.pick()
        print(f"[story] attempt {attempt + 1}: {seed['genre']} / {seed['setting']} / {seed['protagonist']}")
        try:
            s = story_mod.write_story(seed, cfg, data["stories"])
        except Exception as e:
            last_err = e
            print(f"  writer error: {e}")
            continue
        reason = history.is_too_similar(s, data, cfg["similarity_threshold"])
        if reason:
            print(f"  rejected: {reason}")
            last_err = reason
            continue
        return s, seed
    raise RuntimeError(f"Could not get a unique story: {last_err}")


def make_short(cfg: dict, data: dict, offline: bool, do_upload: bool) -> dict:
    s, seed = make_story(cfg, data, offline)
    print(f"[story] '{s['title']}' ({len(s['narration'].split())} words)")
    out = ROOT / "output" / f"{datetime.now():%Y%m%d-%H%M%S}-{slug(s['title'])}"
    out.mkdir(parents=True, exist_ok=True)

    mp3 = out / "voice.mp3"
    if offline:
        words, total = voice.silent(s["narration"], mp3)
    else:
        v = random.choice(cfg["voices"])
        print(f"[voice] {v}")
        words, total = voice.narrate(s["narration"], v, cfg["voice_rate"], mp3)
        if total > cfg["max_seconds"]:
            print(f"  {total:.1f}s is too long, speeding up")
            words, total = voice.narrate(s["narration"], v, "+22%", mp3)
        if total > cfg["max_seconds"]:
            raise RuntimeError(f"Narration still {total:.1f}s, over the limit")
    print(f"[voice] {total:.1f}s")

    captions.build(words, out / "captions.ass", cfg["width"], cfg["height"])
    print("[images] generating...")
    pics = images.get_images(s, seed["visual_style"], out, cfg["width"], cfg["height"], offline)
    durs = video.scene_durations(s, words, total)
    print("[video] rendering...")
    mp4 = video.render(pics, durs, mp3, out / "captions.ass", out / "short.mp4", cfg, ROOT / "assets" / "music")

    video_id = None
    if do_upload and not offline:
        if uploader.can_upload():
            video_id = uploader.upload(mp4, s, cfg)
            print(f"[youtube] uploaded: https://youtube.com/shorts/{video_id}")
        else:
            print("[youtube] secrets not set, skipping upload (video kept as artifact)")
    (out / "story.json").write_text(json.dumps({**s, "seed": seed, "youtube_id": video_id}, indent=2),
                                    encoding="utf-8")
    if not offline:
        history.add(data, s, seeds.key(seed), video_id)
        history.save(data)
    return {"title": s["title"], "file": str(mp4), "youtube_id": video_id}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--no-upload", action="store_true")
    args = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    data = history.load()
    count = args.count or cfg["shorts_per_run"]
    failures = 0
    for i in range(count):
        print(f"\n===== Short {i + 1}/{count} =====")
        try:
            print(make_short(cfg, data, args.offline, not args.no_upload))
        except Exception as e:
            failures += 1
            print(f"FAILED: {e}")
    if failures == count:
        sys.exit(1)


if __name__ == "__main__":
    main()
