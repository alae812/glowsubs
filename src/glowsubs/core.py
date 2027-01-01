"""Core conversion logic for glowsubs.

The module intentionally uses only the Python standard library.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence


@dataclass(frozen=True)
class Word:
    """One timed word from a speech-alignment file."""

    text: str
    start: float
    end: float


def _coerce_word(raw: Any, position: int) -> Word:
    if not isinstance(raw, dict):
        raise ValueError(f"word #{position} is not an object")

    text = raw.get("word", raw.get("text", ""))
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"word #{position} has no text")

    try:
        start = float(raw["start"])
        end = float(raw["end"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"word #{position} needs numeric start/end times") from exc

    if start < 0 or end < start:
        raise ValueError(f"word #{position} has invalid times: {start}..{end}")

    return Word(text=text.strip(), start=start, end=end)


def parse_words(data: Any) -> list[Word]:
    """Extract timed words from common Whisper-like JSON structures.

    Supported shapes:
    - ``[{"word": "hola", "start": 0.0, "end": 0.4}, ...]``
    - ``{"words": [...]}``
    - ``{"segments": [{"words": [...]}, ...]}``
    """

    raw_words: list[Any] = []

    if isinstance(data, list):
        raw_words = data
    elif isinstance(data, dict) and isinstance(data.get("words"), list):
        raw_words = data["words"]
    elif isinstance(data, dict) and isinstance(data.get("segments"), list):
        for segment in data["segments"]:
            if isinstance(segment, dict) and isinstance(segment.get("words"), list):
                raw_words.extend(segment["words"])
    else:
        raise ValueError(
            "unsupported JSON shape: expected a word list, {'words': [...]}, "
            "or {'segments': [{'words': [...]}]}"
        )

    words = [_coerce_word(raw, index + 1) for index, raw in enumerate(raw_words)]
    if not words:
        raise ValueError("no timed words found in the input")
    return sorted(words, key=lambda word: (word.start, word.end))


def load_words(path: str | Path) -> list[Word]:
    """Load and parse a JSON alignment file."""

    with Path(path).open("r", encoding="utf-8") as handle:
        return parse_words(json.load(handle))


def group_words(
    words: Sequence[Word],
    words_per_group: int = 4,
    max_gap: float = 0.8,
    max_duration: float = 3.0,
) -> list[list[Word]]:
    """Group words into short subtitle cues."""

    if words_per_group < 1:
        raise ValueError("words_per_group must be at least 1")
    if max_gap < 0:
        raise ValueError("max_gap cannot be negative")
    if max_duration <= 0:
        raise ValueError("max_duration must be positive")

    groups: list[list[Word]] = []
    current: list[Word] = []

    for word in words:
        if current:
            gap = word.start - current[-1].end
            duration = word.end - current[0].start
            if (
                len(current) >= words_per_group
                or gap > max_gap
                or duration > max_duration
            ):
                groups.append(current)
                current = []
        current.append(word)

    if current:
        groups.append(current)
    return groups


def format_srt_time(seconds: float) -> str:
    total_ms = max(0, round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_ass_time(seconds: float) -> str:
    total_cs = max(0, round(seconds * 100))
    hours, remainder = divmod(total_cs, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    secs, centis = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


def _normalise_keyword(value: str) -> str:
    return re.sub(r"^[^\wÁÉÍÓÚÜÑáéíóúüñ]+|[^\wÁÉÍÓÚÜÑáéíóúüñ]+$", "", value).casefold()


def _is_keyword(text: str, keywords: Iterable[str]) -> bool:
    wanted = {_normalise_keyword(keyword) for keyword in keywords if keyword.strip()}
    return _normalise_keyword(text) in wanted


def _validate_hex_color(color: str) -> str:
    value = color.strip().lstrip("#").upper()
    if not re.fullmatch(r"[0-9A-F]{6}", value):
        raise ValueError("highlight color must be a 6-digit hex color, e.g. FFFF00")
    return value


def render_srt(
    groups: Sequence[Sequence[Word]],
    keywords: Iterable[str] = (),
    highlight_color: str = "FFFF00",
    uppercase: bool = False,
) -> str:
    """Render grouped words as SRT, colouring keyword words."""

    color = _validate_hex_color(highlight_color)
    keyword_list = list(keywords)
    blocks: list[str] = []

    for index, group in enumerate(groups, start=1):
        if not group:
            continue
        start = group[0].start
        end = max(group[-1].end, start + 0.04)
        rendered_words = []
        for word in group:
            text = word.text.upper() if uppercase else word.text
            if _is_keyword(word.text, keyword_list):
                text = f'<font color="#{color}">{text}</font>'
            rendered_words.append(text)
        blocks.append(
            f"{index}\n{format_srt_time(start)} --> {format_srt_time(end)}\n"
            + " ".join(rendered_words)
        )

    return "\n\n".join(blocks) + "\n"


def _ass_color(rgb_hex: str) -> str:
    """Convert RRGGBB to ASS &HAABBGGRR& notation."""

    value = _validate_hex_color(rgb_hex)
    red, green, blue = value[0:2], value[2:4], value[4:6]
    return f"&H00{blue}{green}{red}&"


def format_vtt_time(seconds: float) -> str:
    return format_srt_time(seconds).replace(",", ".")


def _escape_vtt(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_vtt(
    groups: Sequence[Sequence[Word]],
    keywords: Iterable[str] = (),
    highlight_color: str = "FFFF00",
    uppercase: bool = False,
) -> str:
    """Render grouped words as WebVTT for HTML5 players.

    Keyword words are wrapped in a ``<c.keyword>`` class so pages can style
    them with ``::cue(.keyword)``; the highlight colour is documented in a
    NOTE block because WebVTT cues cannot carry inline colours.
    """

    color = _validate_hex_color(highlight_color)
    keyword_list = list(keywords)
    blocks = [f"WEBVTT\n\nNOTE keyword colour #{color}; style with ::cue(.keyword)"]
    for group in groups:
        if not group:
            continue
        start = group[0].start
        end = max(group[-1].end, start + 0.04)
        rendered = []
        for word in group:
            text = _escape_vtt(word.text.upper() if uppercase else word.text)
            if _is_keyword(word.text, keyword_list):
                text = f"<c.keyword>{text}</c>"
            rendered.append(text)
        blocks.append(f"{format_vtt_time(start)} --> {format_vtt_time(end)}\n" + " ".join(rendered))
    return "\n\n".join(blocks) + "\n"


def _escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}").replace("\n", r"\N")


def render_ass(
    groups: Sequence[Sequence[Word]],
    keywords: Iterable[str] = (),
    highlight_color: str = "FFFF00",
    uppercase: bool = False,
) -> str:
    """Render ASS with one event per word.

    Each event shows the whole group while the current word is bold and
    coloured. Keyword words stay coloured even when they are not current.
    """

    highlight = _ass_color(highlight_color)
    white = _ass_color("FFFFFF")
    keyword_list = list(keywords)

    header = f"""[Script Info]
Title: glowsubs
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,64,{white},{highlight},&H00000000&,&H64000000&,1,0,0,0,100,100,0,0,1,4,1,2,60,60,220,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events: list[str] = []
    for group in groups:
        for position, current in enumerate(group):
            start = current.start
            if position + 1 < len(group):
                next_start = group[position + 1].start
                end = min(next_start, max(current.end, start + 0.04))
                if end <= start:
                    end = min(next_start, start + 0.04)
            else:
                end = max(current.end, start + 0.04)
            if end <= start:
                end = start + 0.04

            rendered_words = []
            for word in group:
                text = _escape_ass(word.text.upper() if uppercase else word.text)
                if word is current:
                    rendered_words.append(rf"{{\b1\c{highlight}}}{text}{{\b0\c{white}}}")
                elif _is_keyword(word.text, keyword_list):
                    rendered_words.append(rf"{{\c{highlight}}}{text}{{\c{white}}}")
                else:
                    rendered_words.append(text)

            events.append(
                "Dialogue: 0,"
                f"{format_ass_time(start)},{format_ass_time(end)},Default,,0,0,0,,"
                + " ".join(rendered_words)
            )

    return header + "\n".join(events) + "\n"
