# Roadmap (kanban)

This file is the **source of truth for planned work**. After you publish the repo on GitHub, mirror these items on a **Project board** (see [docs/GITHUB_PROJECT.md](docs/GITHUB_PROJECT.md)).

> Replace `YOUR_USER` in links with your GitHub username or org when the repository is live.

---

## Backlog

| Item | Notes |
|------|--------|
| ComfyUI Manager registry entry | Submit to [ComfyUI-Manager custom node list](https://github.com/ltdrdata/ComfyUI-Manager) for one-click install |
| CI workflow | Run `unittest` on push/PR (Windows + Linux) |
| Example workflow JSON | Ship `examples/tts_timeline_mux.json` in repo |
| Fade in/out per clip | FFmpeg `afade` on each timeline segment |
| Preview waveform in node | Optional UI hint for clip timing |
| Document Autogrow ComfyUI version | Minimum build for `comfy_api` V3 nodes |

---

## In progress

| Item | Notes |
|------|--------|
| Open-source release | README, LICENSE, contributing docs, issue templates |

---

## Done

| Item | Notes |
|------|--------|
| Core FFmpeg timeline mix | `mix_timeline_ffmpeg` with delay, volume, trim |
| Dynamic mixer (path + JSON) | Multiline and JSON `timeline_items` |
| Autogrow mixer (AUDIO cables) | Up to 16 clips, `start_N` / `end_N` |
| Video + audio mux | `Add Timeline Audio To Video` |
| Unit tests (no FFmpeg) | Parsing, registration |
| Legacy 5-track TTS mixer | Kept for older workflows |

---

## GitHub Project board (kanban)

Once the repository exists on GitHub:

1. **Projects** → **New project** → **Board** template.
2. Name it e.g. `ComfyUI Timeline FFmpeg`.
3. Columns: **Backlog** | **Ready** | **In progress** | **Done**.
4. For each row in the tables above, **convert to issue** (or create issues from titles) and add to the board.
5. Link the project on the repo **About** section and in README.

Detailed steps (including GitHub CLI): [docs/GITHUB_PROJECT.md](docs/GITHUB_PROJECT.md).

### Suggested issue labels

Create these under **Issues → Labels**:

| Label | Color idea | Use |
|-------|------------|-----|
| `bug` | red | Defects |
| `enhancement` | blue | Features |
| `documentation` | green | Docs only |
| `good first issue` | purple | Small, welcoming tasks |
| `help wanted` | yellow | Needs community input |
