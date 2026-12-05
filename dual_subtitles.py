"""Build a single ASS subtitle track from two Jellyfin subtitle streams."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass


_TIME = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})$")
_TAG = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str


def _milliseconds(value: str) -> int:
    match = _TIME.match(value.strip())
    if not match:
        raise ValueError(f"Invalid SRT timestamp: {value!r}")
    h, m, s, ms = match.groups()
    return int(h) * 3600000 + int(m) * 60000 + int(s) * 1000 + int(ms.ljust(3, "0")[:3])


def parse_srt(content: str) -> list[Cue]:
    normalized = content.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", normalized.strip()):
        lines = [line for line in block.split("\n") if line.strip()]
        timing_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing_index is None:
            continue
        start_text, end_text = lines[timing_index].split("-->", 1)
        try:
            start = _milliseconds(start_text)
            end = _milliseconds(end_text.strip().split()[0])
        except ValueError:
            continue
        if end <= start:
            continue
        text_lines = lines[timing_index + 1:]
        if not text_lines:
            continue
        text = "\\N".join(_clean(line) for line in text_lines).strip()
        if text:
            cues.append(Cue(start, end, text))
    return cues


def _clean(line: str) -> str:
    line = html.unescape(line)
    line = re.sub(r"(?i)</?(?:i|b|u|font|span)(?:\s+[^>]*)?>", "", line)
    line = _TAG.sub("", line)
    return line.replace("{", "\\{").replace("}", "\\}")


def _ass_time(value: int) -> str:
    cs = max(0, value // 10)
    hours, rest = divmod(cs, 360000)
    minutes, rest = divmod(rest, 6000)
    seconds, centiseconds = divmod(rest, 100)
    return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"


def _dialogue(cue: Cue, style: str) -> str:
    return f"Dialogue: 0,{_ass_time(cue.start)},{_ass_time(cue.end)},{style},,0,0,0,,{cue.text}"


def build_ass(primary_srt: str, secondary_srt: str) -> str:
    primary = parse_srt(primary_srt)
    secondary = parse_srt(secondary_srt)
    if not primary or not secondary:
        raise ValueError("Both subtitle tracks must contain readable SRT cues")
    header = """[Script Info]
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Primary,DejaVu Sans,48,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,40,40,42,1
Style: Secondary,DejaVu Sans,44,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = [(cue, "Primary", 0) for cue in primary]
    events += [(cue, "Secondary", 1) for cue in secondary]
    events.sort(key=lambda row: (row[0].start, row[0].end, row[2]))
    return header + "\n".join(_dialogue(cue, style) for cue, style, _ in events) + "\n"
