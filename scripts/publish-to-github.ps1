# Push main to GitHub (run after: gh auth login)
# Usage: .\scripts\publish-to-github.ps1 -Owner YOUR_GITHUB_USER [-CreateRepo]

param(
    [Parameter(Mandatory = $true)]
    [string]$Owner,
    [switch]$CreateRepo
)

$ErrorActionPreference = "Stop"
$Repo = "ComfyUI_timeline_ffmpeg"

& gh auth status | Out-Null

if ($CreateRepo) {
    & gh repo create "$Owner/$Repo" --public --source . --remote origin --description "ComfyUI custom nodes: timeline audio mixing and video muxing with FFmpeg"
} elseif (-not (git remote get-url origin 2>$null)) {
    git remote add origin "https://github.com/$Owner/$Repo.git"
}

git push -u origin main
Write-Host "Published: https://github.com/$Owner/$Repo"
