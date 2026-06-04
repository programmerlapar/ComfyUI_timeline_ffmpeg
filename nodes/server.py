"""HTTP routes for font listing and preview (@font-face in the ComfyUI UI)."""

from __future__ import annotations

import logging
import mimetypes
from pathlib import Path

from aiohttp import web

from .fonts import get_fonts_api_payload, is_font_path_allowed

logger = logging.getLogger(__name__)

_ROUTES_REGISTERED = False


def register_routes() -> None:
    global _ROUTES_REGISTERED
    if _ROUTES_REGISTERED:
        return

    try:
        from server import PromptServer
    except ImportError:
        logger.warning("ComfyUI_timeline_ffmpeg: PromptServer unavailable; font API routes skipped.")
        return

    routes = PromptServer.instance.routes

    @routes.get("/timeline_ffmpeg/fonts")
    async def list_fonts(_request: web.Request) -> web.Response:
        return web.json_response({"fonts": get_fonts_api_payload()})

    @routes.get("/timeline_ffmpeg/fontfile")
    async def serve_font_file(request: web.Request) -> web.Response:
        raw_path = request.rel_url.query.get("path", "")
        if not raw_path or not is_font_path_allowed(raw_path):
            return web.Response(status=403, text="Font path not allowed.")

        path = Path(raw_path)
        mime, _ = mimetypes.guess_type(str(path))
        if not mime:
            mime = "font/ttf"
        return web.FileResponse(path=path, headers={"Content-Type": mime})

    _ROUTES_REGISTERED = True
    logger.info("ComfyUI_timeline_ffmpeg: registered /timeline_ffmpeg/fonts routes.")
