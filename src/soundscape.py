"""Free, copyright-free horror sound bed, synthesized with FFmpeg (no downloads, no licences).

Layers: low detuned drone + dark room rumble + faint eerie whine for the whole video,
a heartbeat that starts as tension builds, a rising hiss before the last line,
half a second of silence, then a deep boom exactly when the final (twist) line begins.
"""
import random
import subprocess
from pathlib import Path


def final_line_start(narration: str, words: list[dict]) -> float:
    """Time (s) where the last sentence of the narration starts."""
    import re
    sentences = [x for x in re.split(r"(?<=[.!?])\s+", narration.strip()) if x]
    n_last = len(sentences[-1].split()) if sentences else 3
    idx = max(0, len(words) - n_last)
    return words[idx]["start"] if words else 0.0


def build(path: Path, total: float, final_at: float, seed: int | None = None) -> Path:
    rng = random.Random(seed)
    base = rng.choice([41.2, 43.65, 46.25, 49.0, 55.0])  # low E..A, varies the mood per video
    det = base * rng.uniform(1.006, 1.012)
    fifth = base * 1.498
    whine = rng.choice([622.0, 698.5, 740.0, 830.6])
    hb = max(2.0, min(final_at - 9.0, total * 0.45))      # heartbeat starts
    F = final_at
    T = total + 1.5

    drone = (f"0.30*sin(2*PI*{base}*t)*(0.65+0.35*sin(2*PI*0.11*t))"
             f"+0.22*sin(2*PI*{det}*t)"
             f"+0.12*sin(2*PI*{fifth}*t)*(0.5+0.5*sin(2*PI*0.06*t))")
    eerie = f"0.025*sin(2*PI*{whine}*t+3*sin(2*PI*0.4*t))*(0.5+0.5*sin(2*PI*0.05*t))"
    heart = (f"st(0,mod(t-{hb:.3f},0.82));"
             f"gte(t,{hb:.3f})*min(1,(t-{hb:.3f})/4)*0.9*sin(2*PI*52*t)*"
             f"(exp(-26*ld(0))+0.65*gte(ld(0),0.2)*exp(-26*(ld(0)-0.2)))")
    boom = (f"gte(t,{F:.3f})*1.3*sin(2*PI*(34+40*exp(-5*(t-{F:.3f})))*(t-{F:.3f}))"
            f"*exp(-1.6*(t-{F:.3f}))")

    graph = ";".join([
        f"aevalsrc='{drone}':s=44100:d={T:.2f},lowpass=f=320[dr]",
        f"anoisesrc=color=brown:amplitude=0.6:d={T:.2f}:r=44100,lowpass=f=260,"
        f"volume='0.55+0.25*sin(2*PI*0.09*t)':eval=frame[rm]",
        f"aevalsrc='{eerie}':s=44100:d={T:.2f}[ee]",
        "[dr][rm][ee]amix=inputs=3:normalize=0,"
        f"volume='if(between(t,{F - 0.55:.3f},{F:.3f}),0,if(gt(t,{F:.3f}),0.7,1))':eval=frame,"
        "afade=t=in:d=2[bed]",
        f"aevalsrc='{heart}':s=44100:d={T:.2f},lowpass=f=140,"
        f"volume='if(between(t,{F - 0.55:.3f},{F:.3f}),0,1)':eval=frame[hb]",
        f"anoisesrc=color=pink:amplitude=0.5:d={T:.2f}:r=44100,highpass=f=900,"
        f"volume='if(between(t,{F - 3.6:.3f},{F - 0.55:.3f}),0.35*pow((t-{F - 3.6:.3f})/3.05,2),0)':eval=frame[rs]",
        f"aevalsrc='{boom}':s=44100:d={T:.2f}[bm]",
        f"anoisesrc=color=white:amplitude=0.5:d={T:.2f}:r=44100,lowpass=f=1800,"
        f"volume='if(gte(t,{F:.3f}),0.5*exp(-7*(t-{F:.3f})),0)':eval=frame[hit]",
        "[bed][hb][rs][bm][hit]amix=inputs=5:normalize=0,alimiter=limit=0.9,"
        "aformat=channel_layouts=stereo,afade=t=out:st=" + f"{total - 0.8:.3f}:d=1.5[out]",
    ])
    script = path.with_suffix(".filter")
    script.write_text(graph)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-filter_complex_script", str(script),
                    "-map", "[out]", "-t", f"{total + 0.6:.2f}", "-c:a", "pcm_s16le", str(path)], check=True)
    return path
