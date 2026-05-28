# GitHub Project board (kanban) setup

GitHub does not store kanban columns inside the git repo; the board lives in **Projects** on GitHub. This guide connects [ROADMAP.md](../ROADMAP.md) to a live board.

## Quick setup (web UI)

1. Push this repository to GitHub (`main` branch).
2. On the repo page, open **Projects** → **Link a project** → **New project**.
3. Choose the **Board** layout.
4. Default columns work well: **Todo**, **In progress**, **Done**  
   Or rename to match [ROADMAP.md](../ROADMAP.md): **Backlog**, **In progress**, **Done**.
5. Click **+ Add item** and create issues from each backlog row in ROADMAP (or **Convert to issue** from draft items).
6. Pin the project: repo **Settings** → **General** → **Projects** (optional), and add the project URL to README **About**.

## Enable Discussions (optional)

**Settings** → **General** → **Discussions** → Enable.  
Update `.github/ISSUE_TEMPLATE/config.yml` with your real repo URL.

## GitHub CLI (optional)

Install [GitHub CLI](https://cli.github.com/) and authenticate:

```bash
gh auth login
```

Create a board project linked to the repo:

```bash
gh project create --owner YOUR_USER --title "ComfyUI Timeline FFmpeg" --format board
```

List projects to get the project number, then create issues from roadmap titles:

```bash
gh issue create --repo YOUR_USER/ComfyUI_timeline_ffmpeg --title "CI workflow for unit tests" --label enhancement
```

Add issues to the project from the web UI (**Projects** → drag card) or via `gh project item-add` (see `gh project item-add --help`).

## Syncing ROADMAP with the board

- **ROADMAP.md** = human-readable plan in git (good for PRs and releases).
- **GitHub Project** = live kanban; move cards as work starts/finishes.
- When you complete a feature, move the card to **Done** and update the ROADMAP tables in the same PR if you want them to stay aligned.

## Pre-made backlog issues (copy/paste titles)

You can bulk-create issues with these titles (from ROADMAP backlog):

1. ComfyUI Manager registry entry
2. CI workflow for unit tests
3. Example workflow JSON (TTS + timeline + video mux)
4. Per-clip fade in/out (FFmpeg afade)
5. Document minimum ComfyUI version for Autogrow node
