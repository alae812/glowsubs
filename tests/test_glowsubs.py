import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from glowsubs.cli import main
from glowsubs.core import (
    format_ass_time,
    format_srt_time,
    group_words,
    parse_words,
    render_ass,
    render_srt,
    render_vtt,
)


WORDS = [
    {"word": " En", "start": 0.0, "end": 0.2},
    {"word": "este", "start": 0.2, "end": 0.5},
    {"word": "pueblo,", "start": 0.5, "end": 0.9},
    {"word": "si", "start": 1.0, "end": 1.15},
    {"word": "dices", "start": 1.15, "end": 1.45},
    {"word": "OYE", "start": 1.45, "end": 1.9},
    {"word": "aparece", "start": 3.2, "end": 3.7},
    {"word": "Hades", "start": 3.7, "end": 4.2},
]


class ParseWordsTests(unittest.TestCase):
    def test_plain_list(self):
        words = parse_words(WORDS)
        self.assertEqual(len(words), 8)
        self.assertEqual(words[0].text, "En")

    def test_words_object(self):
        words = parse_words({"words": WORDS})
        self.assertEqual(words[-1].text, "Hades")

    def test_segments_with_words(self):
        words = parse_words(
            {"segments": [{"words": WORDS[:3]}, {"words": WORDS[3:]}]}
        )
        self.assertEqual(len(words), 8)

    def test_invalid_shape(self):
        with self.assertRaises(ValueError):
            parse_words({"text": "sin tiempos"})

    def test_invalid_times(self):
        with self.assertRaises(ValueError):
            parse_words([{"word": "mal", "start": 2.0, "end": 1.0}])


class GroupingTests(unittest.TestCase):
    def test_words_per_group(self):
        groups = group_words(parse_words(WORDS), words_per_group=3, max_gap=10)
        self.assertEqual([len(group) for group in groups], [3, 3, 2])

    def test_gap_starts_new_group(self):
        groups = group_words(parse_words(WORDS), words_per_group=10, max_gap=0.8)
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[1][0].text, "aparece")


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.groups = group_words(parse_words(WORDS), words_per_group=4)

    def test_timestamps(self):
        self.assertEqual(format_srt_time(65.432), "00:01:05,432")
        self.assertEqual(format_ass_time(65.432), "0:01:05.43")

    def test_srt_keyword_is_yellow(self):
        srt = render_srt(self.groups, keywords=["oye"])
        self.assertIn("00:00:00,000 --> 00:00:01,150", srt)
        self.assertIn('<font color="#FFFF00">OYE</font>', srt)

    def test_ass_current_word_is_yellow_and_bold(self):
        ass = render_ass(self.groups, keywords=["Hades"])
        self.assertIn("PlayResX: 1080", ass)
        # Yellow FFFF00 in ASS BGR notation, bold for the current word.
        self.assertIn(r"{\b1\c&H0000FFFF&}En{\b0\c&H00FFFFFF&}", ass)
        self.assertEqual(ass.count("Dialogue:"), 8)

    def test_vtt_keyword_class_and_escaping(self):
        vtt = render_vtt(self.groups, keywords=["oye"])
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:00.000 --> 00:00:01.150", vtt)
        self.assertIn("<c.keyword>OYE</c>", vtt)

    def test_uppercase(self):
        srt = render_srt(self.groups, uppercase=True)
        self.assertIn("EN ESTE PUEBLO, SI", srt)


class CliTests(unittest.TestCase):
    def test_cli_writes_srt_and_ass(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "palabras.json"
            source.write_text(json.dumps({"segments": [{"words": WORDS}]}), encoding="utf-8")
            output_base = Path(tmp) / "salida"

            result = main(
                [
                    str(source),
                    "--output",
                    str(output_base),
                    "--format",
                    "both",
                    "--words-per-group",
                    "4",
                    "--keywords",
                    "OYE,Hades",
                ]
            )

            self.assertEqual(result, 0)
            self.assertIn("OYE", output_base.with_suffix(".srt").read_text(encoding="utf-8"))
            self.assertIn("Dialogue:", output_base.with_suffix(".ass").read_text(encoding="utf-8"))

    def test_cli_writes_vtt(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "palabras.json"
            source.write_text(json.dumps(WORDS), encoding="utf-8")
            result = main([str(source), "--format", "vtt", "--keywords", "OYE"])
            self.assertEqual(result, 0)
            self.assertIn("<c.keyword>OYE</c>", source.with_suffix(".vtt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
