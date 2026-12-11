"""Writes a unique mini story with an AI (Gemini free tier, Pollinations as backup)."""
import json
import os
import re
import time

import requests

PROMPT = """You write viral CREEPY story YouTube Shorts in {language}. Original fiction only.

FORMAT: {format_desc}
INGREDIENTS (use creatively, never list them):
- Setting: {setting}
- The fear: {fear}
- Ending idea: {ending}

WRITING RULES
- Narration is {min_words}-{max_words} words (35-45 seconds read slowly). Every word earns its place.
- Line 1 is the HOOK, at most 12 words: name the place, the time or the problem, and make it feel wrong
  immediately. Examples of the energy: "My neighbor waves at me every night at 3 AM." /
  "Rule one of the night shift: never answer the lobby phone."
- Never open with "Once upon a time", "This is a true story" or a question about the viewer's opinion.
- Short, spoken, present-feeling sentences. Concrete sensory details (a sound, a smell, a number).
- Build dread with escalating evidence. Do NOT explain the monster; missing information is scarier.
- The LAST sentence is the gut-punch: at most 10 words, it reframes everything. Ideally it echoes
  line 1 so the Short loops when it replays.
- Creepy, not gory: no blood, wounds, death descriptions, self-harm, abuse or real crimes. No real people,
  brands or places. Advertiser-friendly.
- Split into 7-9 scenes. Each scene = 1-2 sentences of narration + one image prompt.

IMAGE PROMPT RULES
- Scene 1's image must be the most striking, unsettling frame (it is the thumbnail moment).
- Describe ONE clear shot: subject, action, location, light source, camera angle (low angle, over-the-
  shoulder, through a doorway, CCTV view, close-up).
- VARY THE SHOTS like a horror film editor. At most 3 scenes may show the main character's face.
  The others must be: the object or clue being described (close-up), the empty room or hallway,
  a point-of-view shot, a CCTV or phone-screen view, hands, a doorway, a reflection, a silhouette.
- Start each prompt with the SUBJECT OF THAT SHOT (e.g. "Close-up of a cold mug of tea on a mixing desk").
- When the main character appears, describe them the same way each time (an adult, never a child).
- Show threats only partly: silhouettes, shadows, a shape at the end of a hallway, eyes in the dark,
  a hand on a doorframe. Never gore. Never text, signs or words in the image.

Must be clearly different from these earlier stories (no reused plots, twists or titles):
{avoid}

Return ONLY JSON:
{{
  "title": "curiosity-gap title, max 50 characters, no spoilers, no hashtags",
  "premise": "one sentence: the plot and the twist",
  "character_look": "short visual description of the adult main character",
  "location_look": "short visual description of the location",
  "scenes": [{{"text": "narration", "image_prompt": "visual"}}],
  "description": "1-2 creepy teaser sentences, no spoilers",
  "tags": ["8-12 tags such as scary stories, horror shorts, creepy"]
}}"""


def _gemini(prompt: str, models: list[str]) -> str:
    """Tries each model in order; a 404 (retired / not enabled for this key) moves on to the next."""
    last = None
    for m in models:
        try:
            return _gemini_one(prompt, m)
        except requests.HTTPError as e:
            last = e
            code = e.response.status_code if e.response is not None else 0
            print(f"  gemini model {m} failed ({code}), trying next")
            if code not in (400, 403, 404, 429, 500, 503):
                raise
    raise last or RuntimeError("no gemini model worked")


def _gemini_one(prompt: str, model: str) -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 1.1, "responseMimeType": "application/json"},
    }
    r = requests.post(url, params={"key": key}, json=body, timeout=120)
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def _pollinations(prompt: str) -> str:
    r = requests.post(
        "https://text.pollinations.ai/openai",
        json={"model": "openai", "messages": [{"role": "user", "content": prompt}],
              "response_format": {"type": "json_object"}, "seed": int(time.time())},
        timeout=180,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _parse(raw: str) -> dict:
    raw = raw.strip()
    m = re.search(r"\{.*\}", raw, re.S)
    data = json.loads(m.group(0) if m else raw)
    scenes = [s for s in data["scenes"] if s.get("text", "").strip()]
    if not 4 <= len(scenes) <= 10:
        raise ValueError(f"bad scene count {len(scenes)}")
    data["scenes"] = scenes
    data["narration"] = " ".join(s["text"].strip() for s in scenes)
    data["title"] = data["title"].strip().strip('"')[:90]
    data["tags"] = [t.strip("# ") for t in data.get("tags", []) if t.strip()][:15]
    return data


def write_story(seed: dict, cfg: dict, previous: list[dict]) -> dict:
    avoid = "\n".join(f"  - {s['title']}: {s['premise']}" for s in previous[-40:]) or "  (none yet)"
    prompt = PROMPT.format(
        language=cfg["language"], min_words=cfg["target_words"][0], max_words=cfg["target_words"][1],
        avoid=avoid, **{k: seed[k] for k in ("format_desc", "setting", "fear", "ending")},
    )
    errors = []
    for name, fn in (("gemini", lambda: _gemini(prompt, cfg["gemini_models"])),
                     ("pollinations", lambda: _pollinations(prompt))):
        for attempt in range(2):
            try:
                story = _parse(fn())
                words = len(story["narration"].split())
                if words < cfg["target_words"][0] * 0.75 or words > cfg["target_words"][1] * 1.3:
                    raise ValueError(f"narration has {words} words")
                story["writer"] = name
                return story
            except Exception as e:  # try again, then fall back to next writer
                errors.append(f"{name}#{attempt + 1}: {e}")
                time.sleep(3)
    raise RuntimeError("All story writers failed: " + " | ".join(errors))
