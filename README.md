## ComfyUI Timeline FFmpeg Nodes

### Nodes

- **Timeline TTS Mixer - FFmpeg**: Mix up to 5 audio files (legacy).
- **Timeline Audio Mixer (Dynamic) - FFmpeg**: Mix *any number* of audio files by providing a timeline list or JSON.
- **Audio To WAV Path - FFmpeg**: Convert an in-graph `AUDIO` into a saved `.wav` file path.
- **Timeline Audio Mixer (Dynamic → AUDIO) - FFmpeg**: Same as the dynamic mixer, but returns an `AUDIO` output (plus the saved path).
- **Timeline Audio Mixer (Autogrow) - FFmpeg**: Connect `AUDIO` cables (`audio_1`, `audio_2`, … up to 16). Set matching `start_N` / `end_N` per clip (free, local FFmpeg — uses ComfyUI’s built-in node API, not paid cloud nodes).
- **Add Timeline Audio To Video - FFmpeg**: Mux a video file + audio file into a final video.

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

### Notes

- All **relative paths** are resolved relative to your ComfyUI root folder.
- Output is written into ComfyUI `output/` (same as other nodes).

### Tests

This repo includes basic unit tests (no FFmpeg required).

Run:

```bash
python -m unittest discover -s tests -p "test_*.py"
```


