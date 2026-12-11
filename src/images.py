"""Gets one vertical picture per scene: Pollinations AI (free) -> Pexels (free key) -> gradient."""
import os
import random
import time
from pathlib import Path
from urllib.parse import quote

import requests
from PIL import Image, ImageDraw, ImageFilter


def _pollinations(prompt: str, w: int, h: int, seed: int) -> bytes:
    url = f"https://image.pollinations.ai/prompt/{quote(prompt)}"
    r = requests.get(url, params={"width": w, "height": h, "seed": seed, "nologo": "true",
                                  "model": "flux", "enhance": "false"}, timeout=180)
    r.raise_for_status()
    if not r.headers.get("content-type", "").startswith("image") or len(r.content) < 20_000:
        raise ValueError("not a real image")
    return r.content


def _pexels(query: str) -> bytes:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        raise RuntimeError("no PEXELS_API_KEY")
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                     params={"query": query, "orientation": "portrait", "per_page": 15}, timeout=30)
    r.raise_for_status()
    photos = r.json().get("photos") or []
    if not photos:
        raise ValueError("no pexels result")
    return requests.get(random.choice(photos)["src"]["large2x"], timeout=60).content


def placeholder(path: Path, w: int, h: int, seed: int) -> None:
    rng = random.Random(seed)
    c1 = tuple(rng.randint(10, 80) for _ in range(3))
    c2 = tuple(rng.randint(60, 160) for _ in range(3))
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))
    for _ in range(12):
        x, y, r = rng.randint(0, w), rng.randint(0, h), rng.randint(60, 300)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(min(255, v + 40) for v in c2))
    img.filter(ImageFilter.GaussianBlur(40)).save(path, quality=92)


def _fit(path: Path, w: int, h: int) -> None:
    img = Image.open(path).convert("RGB")
    scale = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    img.crop((left, top, left + w, top + h)).save(path, quality=92)


def get_images(story: dict, style: str, out: Path, w: int, h: int, offline: bool = False) -> list[Path]:
    base_seed = random.randint(1, 10**6)
    look = story.get("character_look", "")
    paths = []
    for i, scene in enumerate(story["scenes"]):
        p = out / f"scene_{i:02d}.jpg"
        prompt = f"{scene['image_prompt']}. Main character: {look}. {style}. vertical composition, no text"
        data = None
        if not offline:
            for attempt in range(3):
                try:
                    data = _pollinations(prompt, w, h, base_seed + i)
                    break
                except Exception as e:
                    print(f"  pollinations failed scene {i} ({e}), retrying")
                    time.sleep(5 * (attempt + 1))
            if data is None:
                try:
                    data = _pexels(" ".join(scene["image_prompt"].split()[:6]))
                except Exception as e:
                    print(f"  pexels failed scene {i} ({e})")
        if data:
            p.write_bytes(data)
            _fit(p, w, h)
        else:
            placeholder(p, w, h, base_seed + i)
        paths.append(p)
    return paths
