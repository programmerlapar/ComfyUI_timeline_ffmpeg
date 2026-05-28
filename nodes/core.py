import json
import os
import subprocess
import time
from pathlib import Path

try:
    import folder_paths
except Exception:
    folder_paths = None


COMFY_ROOT = Path(__file__).resolve().parents[3]


def resolve_path(path_text: str) -> str:
    path_text = (path_text or "").strip().strip('"')

    if not path_text:
        return ""

    path = Path(path_text)

    if path.is_absolute():
        return str(path)

    return str((COMFY_ROOT / path).resolve())


def get_default_output_path(filename: str) -> str:
    if folder_paths:
        output_dir = Path(folder_paths.get_output_directory())
    else:
        output_dir = COMFY_ROOT / "output"

    output_dir.mkdir(parents=True, exist_ok=True)
    return str(output_dir / filename)


def get_output_dir() -> Path:
    if folder_paths:
        return Path(folder_paths.get_output_directory())
    return COMFY_ROOT / "output"


_AUDIO_EXTS = {".wav", ".flac", ".mp3", ".opus", ".ogg", ".m4a", ".aac", ".wma"}


def resolve_existing_audio_path(path_text: str) -> str:
    """
    Resolve an audio path. If the resolved path doesn't exist, try to interpret it as a
    ComfyUI-style filename_prefix (e.g. "output/ComfyUI") and find the newest matching
    audio file under the output directory (including subfolders like output/audio/).
    """
    resolved = resolve_path(path_text)
    if not resolved:
        return ""

    p = Path(resolved)
    if p.exists() and p.is_file():
        return str(p)

    # If it's a directory, also treat as a "prefix search root"
    output_dir = get_output_dir()

    # Many nodes save under output/audio/<prefix>_00001_.flac etc.
    # If user passed "output/ComfyUI", we search for "ComfyUI*" anywhere under output/.
    prefix = p.name

    candidates: list[Path] = []
    try:
        for f in output_dir.rglob(f"{prefix}*"):
            if f.is_file() and f.suffix.lower() in _AUDIO_EXTS:
                candidates.append(f)
    except Exception:
        candidates = []

    if candidates:
        newest = max(candidates, key=lambda x: x.stat().st_mtime)
        return str(newest)

    return str(p)


def run_command(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            shell=False,
        )
    except FileNotFoundError as e:
        exe = command[0] if command else "ffmpeg"
        raise RuntimeError(
            f"Executable not found: {exe}\n\n"
            "FFmpeg is required for these nodes.\n\n"
            "Fix:\n"
            "- Install FFmpeg and make sure `ffmpeg` is available on your PATH.\n"
            "- Verify in a terminal: ffmpeg -version\n"
        ) from e

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg failed.\n\n"
            f"Command:\n{' '.join(command)}\n\n"
            f"STDERR:\n{result.stderr}"
        )

    return result.stdout


def parse_timeline_items(timeline_items_text: str) -> list[tuple[str, float, float]]:
    """
    Returns list of (path, start_seconds, volume).

    Accepts either:
    - JSON: [{"path": "output/a.wav", "start": 1.2, "volume": 1.0}, ...]
    - Multiline: each line "path | start_seconds | volume"
      volume optional (defaults to 1.0). Separator can be '|' or ',' or whitespace.
    """
    text = (timeline_items_text or "").strip()
    if not text:
        return []

    # JSON mode
    if text.startswith("[") or text.startswith("{"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON for timeline items: {e}") from e

        if isinstance(data, dict):
            data = [data]

        if not isinstance(data, list):
            raise ValueError("Timeline JSON must be a list (or a single object).")

        items: list[tuple[str, float, float]] = []
        for idx, obj in enumerate(data, start=1):
            if not isinstance(obj, dict):
                raise ValueError(f"Timeline item #{idx} must be an object.")
            path = str(obj.get("path") or obj.get("file") or obj.get("audio") or "").strip()
            if not path:
                raise ValueError(f"Timeline item #{idx} is missing 'path'.")
            start = float(obj.get("start", obj.get("start_seconds", 0.0)))
            volume = float(obj.get("volume", 1.0))
            items.append((path, start, volume))
        return items

    # Multiline mode
    items: list[tuple[str, float, float]] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        # Prefer explicit separators first
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
        elif "," in line:
            parts = [p.strip() for p in line.split(",")]
        else:
            parts = line.split()

        if len(parts) < 2:
            raise ValueError(
                "Each timeline line must be: path | start_seconds | volume(optional). "
                f"Bad line {line_no}: {raw_line!r}"
            )

        path = parts[0]
        start = float(parts[1])
        volume = float(parts[2]) if len(parts) >= 3 and parts[2] != "" else 1.0
        items.append((path, start, volume))

    return items


MAX_AUTO_GROW_CLIPS = 16
AUTOGROW_AUDIO_NAMES = [f"audio_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]
AUTOGROW_START_NAMES = [f"start_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]
AUTOGROW_END_NAMES = [f"end_{i}" for i in range(1, MAX_AUTO_GROW_CLIPS + 1)]


def autogrow_float_value(values: dict | None, key: str, default: float = 0.0) -> float:
    if not values or key not in values or values[key] is None:
        return default
    return float(values[key])


def mix_timeline_ffmpeg(
    resolved_items: list[tuple[str, float, float, float]],
    output_filename: str,
    background_path: str = "",
    normalize: bool = False,
    sample_rate: int = 48000,
    channels: int = 2,
) -> str:
    """
    Mix audio files on a timeline via FFmpeg.

    Each item is (file_path, timeline_start_seconds, volume, source_trim_end_seconds).
    source_trim_end_seconds: trim source to this length from t=0; 0 = use full clip.
    """
    if not resolved_items:
        raise ValueError("No audio clips to mix.")

    command = ["ffmpeg", "-y"]

    input_index = 0
    background_index = None
    if background_path:
        if not os.path.exists(background_path):
            raise FileNotFoundError(f"Background audio file not found: {background_path}")
        command.extend(["-i", background_path])
        background_index = input_index
        input_index += 1

    item_indexes: list[int] = []
    for file_path, _, _, _ in resolved_items:
        command.extend(["-i", file_path])
        item_indexes.append(input_index)
        input_index += 1

    filter_parts: list[str] = []
    mix_inputs: list[str] = []
    channel_layout = "mono" if int(channels) == 1 else "stereo"

    if background_index is not None:
        bg_label = "bg"
        filter_parts.append(
            f"[{background_index}:a]aformat=sample_rates={int(sample_rate)}:channel_layouts={channel_layout}[{bg_label}]"
        )
        mix_inputs.append(f"[{bg_label}]")

    for i, ((_, start_seconds, volume, trim_end), ffmpeg_input_index) in enumerate(
        zip(resolved_items, item_indexes), start=1
    ):
        delay_ms = int(round(start_seconds * 1000))
        label = f"a{i}"
        chain = (
            f"[{ffmpeg_input_index}:a]"
            f"aformat=sample_rates={int(sample_rate)}:channel_layouts={channel_layout}"
        )
        if trim_end > 0:
            chain += f",atrim=0:{float(trim_end)},asetpts=PTS-STARTPTS"
        chain += f",adelay={delay_ms}:all=1"
        if volume != 1.0:
            chain += f",volume={volume}"
        chain += f"[{label}]"
        filter_parts.append(chain)
        mix_inputs.append(f"[{label}]")

    total_inputs = len(mix_inputs)
    if total_inputs == 1:
        filter_complex = ";".join(filter_parts) + f";{mix_inputs[0]}anull[out]"
    else:
        filter_complex = (
            ";".join(filter_parts)
            + ";"
            + "".join(mix_inputs)
            + f"amix=inputs={total_inputs}:duration=longest:normalize={1 if normalize else 0}[out]"
        )

    output_path = get_default_output_path(output_filename)
    command.extend(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-ar",
            str(int(sample_rate)),
            "-ac",
            str(int(channels)),
            output_path,
        ]
    )
    run_command(command)
    return output_path


def ensure_torchaudio():
    try:
        import torch  # noqa: F401
        import torchaudio  # noqa: F401
    except Exception as e:
        raise RuntimeError(
            "This node requires torch + torchaudio (they normally ship with ComfyUI). "
            "Install them and restart ComfyUI."
        ) from e


def audio_to_wav_file(audio: dict, output_path: str) -> str:
    """
    Save ComfyUI AUDIO dict to a wav file.
    Expects: audio = {"waveform": Tensor[B,C,T], "sample_rate": int}
    Saves only the first batch item.
    """
    ensure_torchaudio()
    import torch
    import torchaudio

    if audio is None:
        raise ValueError("Audio input is None.")
    if "waveform" not in audio or "sample_rate" not in audio:
        raise ValueError("Audio input must be a dict with keys: 'waveform', 'sample_rate'.")

    waveform = audio["waveform"]
    sample_rate = int(audio["sample_rate"])

    if not isinstance(waveform, torch.Tensor):
        raise ValueError("audio['waveform'] must be a torch.Tensor.")
    if waveform.ndim != 3:
        raise ValueError(f"audio['waveform'] must have shape [B,C,T]. Got {tuple(waveform.shape)}")
    if waveform.shape[0] < 1:
        raise ValueError("audio['waveform'] batch dimension is empty.")

    wav = waveform[0].detach().cpu().to(torch.float32)  # [C,T]
    os.makedirs(str(Path(output_path).parent), exist_ok=True)
    torchaudio.save(output_path, wav, sample_rate, encoding="PCM_S", bits_per_sample=16)
    return output_path


def wav_file_to_audio(path: str) -> dict:
    ensure_torchaudio()
    import torchaudio

    if not os.path.exists(path):
        raise FileNotFoundError(f"Audio file not found: {path}")

    wav, sr = torchaudio.load(path)  # [C,T]
    return {"waveform": wav.unsqueeze(0), "sample_rate": int(sr)}


def always_changed(**_kwargs):
    return time.time()

