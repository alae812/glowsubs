# glowsubs

![GlowSubs demo](assets/demo.svg)

Herramienta pequeña en Python, sin dependencias, que convierte una alineación
de palabras tipo Whisper (palabras con tiempos en JSON) en subtítulos
**palabra a palabra** en formato **SRT** y **ASS**, pensados para vídeos
verticales cortos.

- En **ASS** se genera un evento por palabra: se ve el grupo entero y la
  palabra actual va en **amarillo y negrita** sobre fondo blanco con borde
  negro (lienzo 1080×1920).
- En **SRT** cada grupo es un subtítulo y las palabras clave que elijas van
  en amarillo con etiqueta `<font>`.
- Agrupación configurable: palabras por grupo, pausa máxima y duración
  máxima del grupo.

> English version: [README.en.md](README.en.md)

## Entrada aceptada

Cualquiera de estas tres formas de JSON:

```json
[{"word": "hola", "start": 0.0, "end": 0.4}]
```

```json
{"words": [{"word": "hola", "start": 0.0, "end": 0.4}]}
```

```json
{"segments": [{"words": [{"word": "hola", "start": 0.0, "end": 0.4}]}]}
```

La tercera es el formato `verbose_json` habitual de Whisper/faster-whisper
con tiempos por palabra.

## Uso

Sin instalar nada, desde la raíz del proyecto:

```bash
PYTHONPATH=src python3 -m glowsubs examples/palabras.json \
  --output examples/ejemplo \
  --format both \
  --words-per-group 4 \
  --keywords OYE,Hades
```

Eso escribe `examples/ejemplo.srt` y `examples/ejemplo.ass` (ya incluidos en
el repo como salida de ejemplo).

O instalándolo como comando:

```bash
pip install .
glowsubs words.json --keywords OYE,Hades
```

### Opciones

| Opción | Por defecto | Qué hace |
| --- | --- | --- |
| `--format srt\|ass\|both` | `both` | Formato(s) de salida |
| `-o, --output` | junto al JSON | Archivo de salida; con `both` es la base sin extensión |
| `--words-per-group N` | `4` | Máximo de palabras por subtítulo |
| `--max-gap SEG` | `0.8` | Una pausa mayor fuerza subtítulo nuevo |
| `--max-duration SEG` | `3.0` | Duración máxima de un grupo |
| `--keywords A,B` | — | Palabras siempre en amarillo |
| `--highlight-color RRGGBB` | `FFFF00` | Color de resaltado |
| `--uppercase` | — | Subtítulos en mayúsculas |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Licencia

MIT — ver [LICENSE](LICENSE).


WebVTT: `--format vtt` (o `--format all` para SRT+ASS+VTT). Las palabras clave van con clase `<c.keyword>` para estilarlas con `::cue(.keyword)`.


## Instalación

```bash
pip install glowsubs
```
