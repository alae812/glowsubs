# glowsubs

![GlowSubs demo](assets/demo.svg)

A small, dependency-free Python tool that converts Whisper-style word
alignments (timed words in JSON) into **word-by-word** subtitles in **SRT**
and **ASS** format, aimed at short vertical videos.

- The **ASS** output has one event per word: the whole group stays visible
  while the current word is shown in **bold yellow** (1080×1920 canvas,
  white text with a black outline).
- The **SRT** output has one cue per group, with your chosen keywords
  coloured yellow via a `<font>` tag.
- Configurable grouping: words per group, maximum pause, and maximum group
  duration.

> Versión en español: [README.md](README.md)

## Accepted input

Any of these three JSON shapes:

```json
[{"word": "hello", "start": 0.0, "end": 0.4}]
```

```json
{"words": [{"word": "hello", "start": 0.0, "end": 0.4}]}
```

```json
{"segments": [{"words": [{"word": "hello", "start": 0.0, "end": 0.4}]}]}
```

The third one is the usual Whisper/faster-whisper `verbose_json` output with
word timestamps.

## Usage

Without installing anything, from the project root:

```bash
PYTHONPATH=src python3 -m glowsubs examples/palabras.json \
  --output examples/ejemplo \
  --format both \
  --words-per-group 4 \
  --keywords OYE,Hades
```

This writes `examples/ejemplo.srt` and `examples/ejemplo.ass` (both already
included in the repo as sample output).

Or install it as a command:

```bash
pip install .
glowsubs words.json --keywords OYE,Hades
```

### Options

| Option | Default | What it does |
| --- | --- | --- |
| `--format srt\|ass\|both` | `both` | Output format(s) |
| `-o, --output` | next to the JSON | Output file; with `both` it is the base name |
| `--words-per-group N` | `4` | Maximum words per subtitle |
| `--max-gap SEC` | `0.8` | A longer pause starts a new subtitle |
| `--max-duration SEC` | `3.0` | Maximum group duration |
| `--keywords A,B` | — | Words that are always yellow |
| `--highlight-color RRGGBB` | `FFFF00` | Highlight colour |
| `--uppercase` | — | Uppercase subtitles |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).


WebVTT: `--format vtt` (or `--format all` for SRT+ASS+VTT). Keyword words carry a `<c.keyword>` class, styleable via `::cue(.keyword)`.


## Install

```bash
pip install glowsubs
```
