"""Bold word-by-word captions (current word highlighted yellow), as an .ass subtitle file."""
import re
from pathlib import Path

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,3,2,80,80,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ts(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _clean(w: str) -> str:
    return re.sub(r"[{}\\]", "", w).upper()


def build(words: list[dict], path: Path, w: int, h: int, per_line: int = 3) -> None:
    lines = [HEADER.format(w=w, h=h, size=int(w * 0.078), margin=int(h * 0.30))]
    groups, cur = [], []
    for wd in words:
        cur.append(wd)
        if len(cur) == per_line or sum(len(x["word"]) + 1 for x in cur) >= 15 or re.search(r"[.!?,;:]$", wd["word"]):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    for gi, g in enumerate(groups):
        group_end = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else g[-1]["end"] + 0.3
        for i, wd in enumerate(g):
            start = wd["start"]
            end = g[i + 1]["start"] if i + 1 < len(g) else group_end
            if end <= start:
                continue
            text = " ".join(
                ("{\\c&H2B2BE8&\\fscx112\\fscy112}" + _clean(x["word"]) + "{\\r}") if j == i else _clean(x["word"])
                for j, x in enumerate(g)
            )
            lines.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{text}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
