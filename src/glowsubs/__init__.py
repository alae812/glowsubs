"""glowsubs: word-by-word subtitles from Whisper-style alignments."""

from .core import Word, group_words, load_words, parse_words, render_ass, render_srt

__all__ = [
    "Word",
    "group_words",
    "load_words",
    "parse_words",
    "render_ass",
    "render_srt",
]

__version__ = "0.1.0"
