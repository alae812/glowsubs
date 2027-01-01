"""Command-line interface for glowsubs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .core import group_words, load_words, render_ass, render_srt, render_vtt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="glowsubs",
        description=(
            "Convierte una alineación de palabras tipo Whisper en "
            "subtítulos palabra a palabra SRT y/o ASS."
        ),
    )
    parser.add_argument("input", help="archivo JSON con palabras y tiempos")
    parser.add_argument(
        "-o",
        "--output",
        help=(
            "archivo de salida; con --format both se usa como base "
            "(se escriben .srt y .ass)"
        ),
    )
    parser.add_argument(
        "--format",
        choices=("srt", "ass", "vtt", "both", "all"),
        default="both",
        help="formato de salida: srt, ass, vtt, both (srt+ass) o all (por defecto: both)",
    )
    parser.add_argument(
        "--words-per-group",
        type=int,
        default=4,
        help="máximo de palabras por subtítulo (por defecto: 4)",
    )
    parser.add_argument(
        "--max-gap",
        type=float,
        default=0.8,
        help="pausa en segundos que fuerza un subtítulo nuevo (por defecto: 0.8)",
    )
    parser.add_argument(
        "--max-duration",
        type=float,
        default=3.0,
        help="duración máxima de un grupo en segundos (por defecto: 3.0)",
    )
    parser.add_argument(
        "--keywords",
        default="",
        help="palabras clave separadas por comas, siempre en amarillo",
    )
    parser.add_argument(
        "--highlight-color",
        default="FFFF00",
        help="color de resaltado en hexadecimal RRGGBB (por defecto: FFFF00)",
    )
    parser.add_argument(
        "--uppercase",
        action="store_true",
        help="escribir los subtítulos en mayúsculas",
    )
    return parser


def _output_paths(input_path: Path, output: str | None, output_format: str) -> dict[str, Path]:
    if output:
        requested = Path(output)
        if output_format in {"both", "all"}:
            base = requested.with_suffix("") if requested.suffix.lower() in {".srt", ".ass", ".vtt"} else requested
            formats = ("srt", "ass") if output_format == "both" else ("srt", "ass", "vtt")
            return {fmt: base.with_suffix(f".{fmt}") for fmt in formats}
        return {output_format: requested}

    if output_format in {"both", "all"}:
        formats = ("srt", "ass") if output_format == "both" else ("srt", "ass", "vtt")
        return {fmt: input_path.with_suffix(f".{fmt}") for fmt in formats}
    return {output_format: input_path.with_suffix(f".{output_format}")}


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    input_path = Path(args.input)
    keywords = [item.strip() for item in args.keywords.split(",") if item.strip()]

    try:
        words = load_words(input_path)
        groups = group_words(
            words,
            words_per_group=args.words_per_group,
            max_gap=args.max_gap,
            max_duration=args.max_duration,
        )
        rendered = {
            "srt": render_srt(
                groups,
                keywords=keywords,
                highlight_color=args.highlight_color,
                uppercase=args.uppercase,
            ),
            "vtt": render_vtt(
                groups,
                keywords=keywords,
                highlight_color=args.highlight_color,
                uppercase=args.uppercase,
            ),
            "ass": render_ass(
                groups,
                keywords=keywords,
                highlight_color=args.highlight_color,
                uppercase=args.uppercase,
            ),
        }
        paths = _output_paths(input_path, args.output, args.format)
        for output_format, path in paths.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(rendered[output_format], encoding="utf-8")
            print(path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    return 0


def main_entry() -> None:
    raise SystemExit(main())


if __name__ == "__main__":
    main_entry()
