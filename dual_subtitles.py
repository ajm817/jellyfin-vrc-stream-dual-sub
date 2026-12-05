"""Utilities for combining two text subtitle tracks into one ASS subtitle file."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass


_TIME_RE = re.compile(
    r"^(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})[,.](?P<ms>\d{1,3})$"
)
_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str


def _to_ms(value: str) -> int:
    match = _TIME_RE.match(value.strip())
    if not match:
        raise ValueError(f"Invalid subtitle timestamp: {value!r}")
    milliseconds = int(match.group("ms").ljust(3, "0")[:3])
    return (
        int(match.group("h")) * 3_600_000
        + int(match.group("m")) * 60_000
        + int(match.group("s")) * 1_000
        + milliseconds
    )


def parse_srt(content: str) -> list[Cue]:
    """Parse ordinary SRT cues, tolerating optional cue numbers and settings."""
    normalized = content.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    for block in re.split(r"\n\s*\n", normalized.strip()):
        lines = [line.strip("\ufeff") for line in block.split("\n") if line.strip()]
        time_line_index = next(
            (i for i, line in enumerate(lines) if "-->" in line), None
        )
        if time_line_index is None:
            continue
        timing = lines[time_line_index].split("-->", 1)
        start_text = timing[0].strip()
        end_text = timing[1].strip().split()[0]
        try:
            start, end = _to_ms(start_text), _to_ms(end_text)
        except ValueError:
            continue
        if end <= start:
            continue
        text_lines = lines[time_line_index + 1 :]
        if not text_lines:
            continue
        cue_text = "\\N".join(_clean_line(line) for line in text_lines).strip()
        if cue_text:
            cues.append(Cue(start, end, cue_text))
    return cues


def _clean_line(line: str) -> str:
    line = html.unescape(line)
    line = re.sub(r"(?i)</?(?:i|b|u|font|span)(?:\s+[^>]*)?>", "", line)
    line = _TAG_RE.sub("", line)
    # Prevent subtitle text from being interpreted as ASS override commands.
    return line.replace("{", "\\{").replace("}", "\\}")


def _ass_time(milliseconds: int) -> str:
    centiseconds = max(0, milliseconds // 10)
    hours, remainder = divmod(centiseconds, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    seconds, cs = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{seconds:02d}.{cs:02d}"


def _dialogue(cue: Cue, style: str) -> str:
    return (
        f"Dialogue: 0,{_ass_time(cue.start)},{_ass_time(cue.end)},"
        f"{style},,0,0,0,,{cue.text}"
    )


def build_ass(primary_srt: str, secondary_srt: str) -> str:
    """Build one ASS track with primary captions at bottom and secondary above."""
    primary = parse_srt(primary_srt)
    secondary = parse_srt(secondary_srt)
    if not primary and not secondary:
        raise ValueError("Both subtitle tracks are empty or unsupported")

    header = """[Script Info]
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Primary,Arial,48,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,40,40,42,1
Style: Secondary,Arial,44,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,2,40,40,100,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # Sort by numeric milliseconds, not formatted timestamp strings (which
    # would place 10-hour cues before 2-hour cues).
    timed_events = [
        (cue, "Primary", 0) for cue in primary
    ] + [
        (cue, "Secondary", 1) for cue in secondary
    ]
    timed_events.sort(key=lambda event: (event[0].start, event[0].end, event[2]))
    events = [_dialogue(cue, style) for cue, style, _priority in timed_events]
    return header + "\n".join(events) + "\n"
