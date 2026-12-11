"""Writes a unique mini story with an AI (Gemini free tier, Pollinations as backup)."""
import json
import os
import re
import time

import requests

PROMPT = """You are a top YouTube Shorts storyteller. Write ONE original, gripping mini story in {language}.

Story ingredients (use them creatively, don't list them):
- Genre: {genre}
- Setting: {setting}
- Main character: {protagonist}
- Twist idea: {twist}
- Tone: {tone}

Rules:
- Narration is {min_words}-{max_words} words total, read aloud in under 55 seconds.
- Sentence 1 is a scroll-stopping HOOK (a strange fact, a question, or a shocking moment). No "Once upon a time".
- Short, punchy, spoken-style sentences. Build tension, then a satisfying twist in the last 2 sentences.
- Fully original: no famous stories, no real living people, no copyrighted characters.
- Family-friendly: no gore, no explicit content.
- Split narration into 5-7 scenes. Each scene has its narration text and an image prompt.
- Image prompts: describe ONE clear visual (subject, action, setting, lighting, camera angle). Repeat the
  main character's look in every prompt so they stay consistent. No text or words in images.
- Must be clearly different from these previous stories (do not reuse their plots, twists or titles):
{avoid}

Return ONLY JSON in this exact shape:
{{
  "title": "catchy title under 60 characters, no hashtags",
  "premise": "one-sentence summary of the plot and twist",
  "character_look": "short visual description of the main character",
  "scenes": [{{"text": "narration for this scene", "image_prompt": "visual description"}}],
  "description": "2-3 sentence YouTube description that teases without spoiling",
  "tags": ["8-12 relevant tags"]
}}"""


def _gemini(prompt: str, model: str) -> str:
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
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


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
    if not 3 <= len(scenes) <= 9:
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
        avoid=avoid, **{k: seed[k] for k in ("genre", "setting", "protagonist", "twist", "tone")},
    )
    errors = []
    for name, fn in (("gemini", lambda: _gemini(prompt, cfg["gemini_model"])),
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
