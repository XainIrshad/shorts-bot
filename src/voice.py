"""Free narration with Microsoft Edge neural voices (edge-tts), with word timings for captions."""
import asyncio
import subprocess
from pathlib import Path

import edge_tts


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


async def _speak(text: str, voice: str, rate: str, mp3: Path, pitch: str = "+0Hz") -> list[dict]:
    words = []
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    with open(mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append({"word": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
    return words


def estimate_words(text: str, total: float) -> list[dict]:
    """Fallback timings spread by word length (used offline or if boundaries are missing)."""
    tokens = text.split()
    weights = [len(t) + 2 for t in tokens]
    scale = total / sum(weights)
    t, out = 0.0, []
    for tok, wgt in zip(tokens, weights):
        out.append({"word": tok, "start": t, "end": t + wgt * scale})
        t += wgt * scale
    return out


def narrate(text: str, voice: str, rate: str, mp3: Path, pitch: str = "+0Hz") -> tuple[list[dict], float]:
    words = asyncio.run(_speak(text, voice, rate, mp3, pitch))
    total = duration(mp3)
    if len(words) < len(text.split()) * 0.6:
        words = estimate_words(text, total)
    return words, total


def silent(text: str, mp3: Path, wpm: int = 165) -> tuple[list[dict], float]:
    """Offline test mode: silent track with estimated timings."""
    total = len(text.split()) / wpm * 60
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=44100:cl=stereo", "-t", f"{total:.2f}", "-q:a", "4", str(mp3)], check=True)
    return estimate_words(text, total), total
