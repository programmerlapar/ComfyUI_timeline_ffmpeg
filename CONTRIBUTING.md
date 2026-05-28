# Contributing

Thanks for helping improve **ComfyUI_timeline_ffmpeg**. This project mixes timeline audio with FFmpeg inside ComfyUI workflows.

## Before you start

1. Read the [README](README.md) for install and node usage.
2. Check the [roadmap / kanban](ROADMAP.md) so you do not duplicate work in progress.
3. Open an issue (or comment on an existing one) for larger changes before opening a PR.

## Development setup

1. Clone into ComfyUI custom nodes:

   ```bash
   cd ComfyUI/custom_nodes
   git clone https://github.com/YOUR_USER/ComfyUI_timeline_ffmpeg.git
   ```

2. Install FFmpeg and confirm it is on your `PATH`:

   ```bash
   ffmpeg -version
   ```

3. Optional dev dependencies (pytest):

   ```bash
   pip install -r requirements-dev.txt
   ```

4. Run unit tests (no FFmpeg required):

   ```bash
   python -m unittest discover -s tests -p "test_*.py"
   ```

   Or with pytest:

   ```bash
   pytest tests/
   ```

## Pull requests

- Keep changes focused; one feature or fix per PR when possible.
- Match existing code style (plain Python, minimal abstraction).
- Add or update tests for parsing, registration, or other logic that does not need a full ComfyUI runtime.
- Update README or node tooltips if behavior or inputs change.
- Fill out the PR template.

## Reporting bugs

Use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.yml) and include:

- ComfyUI version (desktop / portable / git)
- FFmpeg version (`ffmpeg -version`)
- Node name and minimal workflow steps
- Full error text from the ComfyUI console

## Feature requests

Use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.yml). Describe the workflow you are trying to build (e.g. TTS + SFX + video mux).

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). Be respectful and constructive.
