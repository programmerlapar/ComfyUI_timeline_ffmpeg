# ComfyUI Timeline FFmpeg

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![ComfyUI](https://img.shields.io/badge/ComfyUI-custom%20node-8A2BE2)](https://github.com/comfyanonymous/ComfyUI)

**Timeline audio mixing and video muxing for ComfyUI** — place multiple clips on a timeline (TTS, SFX, music) with **FFmpeg**, then mux onto video. Works with in-graph `AUDIO` tensors and file paths. No paid cloud APIs; runs locally.

> **Replace placeholders:** After you create the GitHub repo, search this project for `YOUR_USER` and update links (README, issue templates, `config.yml`).

## Features

- Mix **any number** of audio files on a timeline (start time, volume, optional trim).
- **Autogrow** node: connect `audio_1`, `audio_2`, … and type `start_N` / `end_N` in seconds (ComfyUI V3 node API).
- **Dynamic** mixer: paste a multiline list or JSON of file paths.
- Convert ComfyUI `AUDIO` ↔ WAV on disk for FFmpeg.
- Mux final audio onto a video file.

## Requirements

| Dependency | Notes |
|------------|--------|
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Custom node install |
| **FFmpeg** on `PATH` | `ffmpeg -version` must work in a terminal |
| Python 3.10+ | Matches typical ComfyUI installs |
| `torch` + `torchaudio` | Usually bundled with ComfyUI (needed for `AUDIO` I/O) |
| ComfyUI **V3 / comfy_api** | Required only for **Timeline Audio Mixer (Autogrow)** |

## Installation

### Manual (recommended for development)

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/YOUR_USER/ComfyUI_timeline_ffmpeg.git
```

Restart ComfyUI. Nodes appear under categories such as `audio/ffmpeg` and `video/ffmpeg`.

### ComfyUI Manager

Once listed in the [ComfyUI-Manager](https://github.com/ltdrdata/ComfyUI-Manager) registry, search for **Timeline FFmpeg** and install. Until then, use manual clone (see [ROADMAP](ROADMAP.md)).

### FFmpeg on Windows

1. Install FFmpeg (e.g. [gyan.dev builds](https://www.gyan.dev/ffmpeg/builds/) or `winget install ffmpeg`).
2. Add the `bin` folder to your system **PATH**.
3. Restart ComfyUI and verify: `ffmpeg -version`.

## Nodes

| Node | Purpose |
|------|---------|
| **Timeline TTS Mixer - FFmpeg** | Mix up to 5 audio files (legacy). |
| **Timeline Audio Mixer (Dynamic) - FFmpeg** | Mix any number of clips via timeline list or JSON. |
| **Audio To WAV Path - FFmpeg** | Save in-graph `AUDIO` to a `.wav` path. |
| **Timeline Audio Mixer (Dynamic → AUDIO) - FFmpeg** | Dynamic mixer; returns `AUDIO` + path. |
| **Timeline Audio Mixer (Autogrow) - FFmpeg** | Connect `audio_1`…`audio_16`; set `start_N` / `end_N` (seconds). |
| **Add Timeline Audio To Video - FFmpeg** | Mux video + audio → final video. |

### Timeline Audio Mixer (Autogrow)

1. Connect Edge-TTS (or any node) `AUDIO` → `audio_1`, `audio_2`, …
2. Type **start_1**, **start_2**, … in the number fields (not cables) — **seconds as a number** (e.g. `0`, `2.5`, `10`). Integers like `3` are fine.
3. Optional **end_1**, **end_2**, … = trim source length from the start (seconds). `0` = use the full clip.
4. Outputs mixed **AUDIO** + saved path (`final_audio.wav` by default).

**start_N / end_N format:** plain **FLOAT** (seconds). Do not use strings like `"2.5s"` or `"0:02"`. Only fill fields for clips you connected (`start_2` applies to `audio_2`).

Works with FLAC/WAV from Save Audio — clips are converted internally before FFmpeg mixing.

### Timeline Audio Mixer (Dynamic) usage

The `timeline_items` input supports **two formats**.

#### 1) Multiline format

Each line is:

`path | start_seconds | volume(optional)`

Example:

```text
output/tts_01.wav | 0.0 | 1.0
output/tts_02.wav | 2.5 | 0.8
output/sfx.wav    | 6.0 | 1.2
```

You can also use commas instead of `|`.

#### 2) JSON format

Example:

```json
[
  { "path": "output/tts_01.wav", "start": 0.0, "volume": 1.0 },
  { "path": "output/tts_02.wav", "start": 2.5, "volume": 0.8 }
]
```

## Paths and output

- **Relative paths** are resolved from your ComfyUI root folder.
- Output files are written under ComfyUI `output/` (same as other nodes).
- If a path looks like a **prefix** (e.g. `output/ComfyUI`), the node may pick the newest matching audio file under `output/`.

## Example workflow

```text
[Edge TTS / Save Audio] → AUDIO → Timeline Audio Mixer (Autogrow)
                                      ↓ AUDIO + wav path
[Video file] ─────────────→ Add Timeline Audio To Video → final_video.mp4
```

## Tests

Unit tests cover parsing and node registration (**no FFmpeg required**).

```bash
python -m unittest discover -s tests -p "test_*.py"
```

With pytest:

```bash
pip install -r requirements-dev.txt
pytest tests/
```

## Roadmap & kanban

Planned work lives in [ROADMAP.md](ROADMAP.md). After publishing to GitHub, create a **Project board** and track issues there — see [docs/GITHUB_PROJECT.md](docs/GITHUB_PROJECT.md).

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Security

See [SECURITY.md](SECURITY.md) for reporting vulnerabilities.

## License

[MIT](LICENSE) — see file for copyright notice. Update the copyright line in `LICENSE` with your name or org if you prefer.
