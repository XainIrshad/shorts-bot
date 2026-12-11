"""Turns pictures + voice + captions into a vertical Short with FFmpeg (Ken Burns motion + crossfades)."""
import random
import subprocess
from pathlib import Path

FADE = 0.4

MOTIONS = [
    # (zoom, x, y) expressions for zoompan; N = frames in this scene
    ("1+0.20*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),            # zoom in
    ("1.20-0.20*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),          # zoom out
    ("1.18", "(iw-iw/zoom)*on/{N}", "ih/2-(ih/zoom/2)"),                   # pan right
    ("1.18", "(iw-iw/zoom)*(1-on/{N})", "ih/2-(ih/zoom/2)"),               # pan left
    ("1.18", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(1-on/{N})"),               # pan up
]


def scene_durations(story: dict, words: list[dict], total: float) -> list[float]:
    counts = [len(s["text"].split()) for s in story["scenes"]]
    n_tokens = sum(counts)
    starts, cum = [0.0], 0
    for c in counts[:-1]:
        cum += c
        idx = min(len(words) - 1, round(cum / n_tokens * len(words)))
        starts.append(words[idx]["start"])
    end = total + 0.6
    durs = [b - a for a, b in zip(starts, starts[1:] + [end])]
    return [max(d, 1.0) for d in durs]


def render(images: list[Path], durs: list[float], voice: Path, ass: Path, out: Path,
           cfg: dict, music_dir: Path, bed: Path | None = None) -> Path:
    w, h, fps = cfg["width"], cfg["height"], cfg["fps"]
    n = len(images)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stats"]
    for img in images:
        cmd += ["-i", str(img.resolve())]
    cmd += ["-i", str(voice.resolve())]
    if bed:
        cmd += ["-i", str(bed.resolve())]
    music = sorted(p for p in music_dir.glob("*") if p.suffix.lower() in {".mp3", ".m4a", ".wav", ".ogg"})
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(random.choice(music).resolve())]

    motions = random.sample(MOTIONS, k=len(MOTIONS))
    parts = []
    for i, d in enumerate(durs):
        length = d + (FADE if i < n - 1 else 0)
        frames = max(2, round(length * fps))
        z, x, y = (e.format(N=frames) for e in motions[i % len(motions)])
        parts.append(
            f"[{i}:v]scale={w * 2}:{h * 2},zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={fps},"
            f"setsar=1,format=yuv420p,trim=duration={length:.3f}[v{i}]"
        )
    last, offset = "v0", 0.0
    for i in range(1, n):
        offset += durs[i - 1]
        parts.append(f"[{last}][v{i}]xfade=transition=fade:duration={FADE}:offset={offset:.3f}[x{i}]")
        last = f"x{i}"
    total = sum(durs)
    look = ("eq=contrast=1.12:saturation=0.72:brightness='-0.045+0.018*sin(11*t)*sin(5.3*t)':eval=frame,"
            "vignette=angle=PI/4.2,noise=alls=9:allf=t,") if cfg.get("horror_look", True) else ""
    parts.append(f"[{last}]{look}ass={ass.name},fade=t=in:d=0.25,fade=t=out:st={total - 0.5:.3f}:d=0.5[vout]")
    a = n
    layers, idx = [f"[{a}:a]"], a + 1
    if bed:
        parts.append(f"[{idx}:a]volume={cfg.get('ambience_volume', 0.32)}[bed]")
        layers.append("[bed]")
        idx += 1
    if music:
        parts.append(f"[{idx}:a]volume={cfg['music_volume']}[m]")
        layers.append("[m]")
    if len(layers) > 1:
        parts.append("".join(layers) + f"amix=inputs={len(layers)}:duration=first:dropout_transition=0:"
                     "normalize=0,alimiter=limit=0.95,apad=pad_dur=0.6[aout]")
    else:
        parts.append(f"[{a}:a]apad=pad_dur=0.6[aout]")

    cmd += ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(out.resolve())]
    subprocess.run(cmd, check=True, cwd=ass.parent)
    return out
