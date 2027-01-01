"""glowsubs: word-by-word subtitles from Whisper-style alignments."""

from .core import Word, group_words, load_words, parse_words, render_ass, render_srt, render_vtt

__all__ = [
    "Word",
    "group_words",
    "load_words",
    "parse_words",
    "render_ass",
    "render_srt",
    "render_vtt",
]

__version__ = "0.2.0"
