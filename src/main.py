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
import captions, history, images, seeds, soundscape, story as story_mod, uploader, video, voice  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SAMPLE = {
    "title": "The Night Shift Has One Extra Rule",
    "premise": "A night guard follows the mall's rules until he finds a rule written in his own handwriting.",
    "character_look": "young security guard in a navy uniform with a flashlight",
    "location_look": "empty shopping mall at night, dim emergency lights, closed shutters",
    "description": "Rule four was never on the list.",
    "tags": ["scary stories", "horror shorts", "creepy"],
    "scenes": [
        {"text": "Rule one of the mall night shift: never look at the mannequins after 3 AM.",
         "image_prompt": "row of mannequins in a dark store window, one head slightly turned"},
        {"text": "Rule two: if the music starts playing, stay inside the security booth.",
         "image_prompt": "security booth glowing in an empty mall corridor"},
        {"text": "Rule three: the cleaner leaves at two. If you see him after two, do not wave.",
         "image_prompt": "silhouette of a man with a mop at the far end of a hallway"},
        {"text": "Tonight the music started. I stayed in the booth, like the rules said.",
         "image_prompt": "guard sitting tense in the booth, monitors glowing"},
        {"text": "On camera four, the cleaner was waving at me. It was 3:12.",
         "image_prompt": "CCTV screen showing a figure waving at the camera"},
        {"text": "I opened the rule book to check. There was a fourth rule now.",
         "image_prompt": "close-up of an old rule book under a flashlight"},
        {"text": "It was in my handwriting. It said: wave back.",
         "image_prompt": "hand holding a flashlight over handwritten words, shadows behind"},
    ],
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def make_preview(mp4: Path, total: float) -> None:
    """Saves a 4x2 sheet of frames to previews/latest.jpg so each run can be checked at a glance."""
    import subprocess
    prev = ROOT / "previews"
    prev.mkdir(exist_ok=True)
    fps = 8 / max(total, 1)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                    f"fps={fps:.4f},scale=270:-1,tile=4x2", "-frames:v", "1", "-q:v", "4",
                    str(prev / "latest.jpg")], check=False)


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
        print(f"[story] attempt {attempt + 1}: {seed['format']} / {seed['setting']} / {seed['fear']}")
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
        pitch = cfg.get("voice_pitch", "+0Hz")
        words, total = voice.narrate(s["narration"], v, cfg["voice_rate"], mp3, pitch)
        if total > cfg["max_seconds"]:
            print(f"  {total:.1f}s is too long, speeding up")
            words, total = voice.narrate(s["narration"], v, "+12%", mp3, pitch)
        if total > cfg["max_seconds"]:
            raise RuntimeError(f"Narration still {total:.1f}s, over the limit")
    print(f"[voice] {total:.1f}s")

    captions.build(words, out / "captions.ass", cfg["width"], cfg["height"])
    print("[images] generating...")
    pics = images.get_images(s, cfg["visual_style"], out, cfg["width"], cfg["height"], offline)
    durs = video.scene_durations(s, words, total)
    bed = None
    if cfg.get("ambience", True):
        final_at = soundscape.final_line_start(s["narration"], words)
        bed = soundscape.build(out / "ambience.wav", total + 0.6, final_at)
        print(f"[sound] horror ambience built, twist hit at {final_at:.1f}s")
    print("[video] rendering...")
    mp4 = video.render(pics, durs, mp3, out / "captions.ass", out / "short.mp4", cfg, ROOT / "assets" / "music", bed)

    make_preview(mp4, total)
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
