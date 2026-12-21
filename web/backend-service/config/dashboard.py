"""
Serves the built React dashboard (web/web-dashboard/dist) from the Backend Service,
so one address serves both the dashboard and the API (SDD 3.7, RAD 3.3).

- A real file inside the dist folder is returned as it is.
- Files under assets/ have hashed names, so they get a 1-year immutable cache.
- index.html (and every other file) gets "no-cache", so a new build is picked up at once.
- Any other path (for example /login, /patients/17) returns index.html, so the
  React router works on refresh (SPA fallback). A missing file under assets/ is a 404.
- Paths with "..", backslashes, ":" or NUL are refused, and every resolved path
  must stay inside the dist folder (no path traversal).
- If the dist folder or its index.html does not exist, a short 404 message is returned;
  the rest of the backend is not affected.
"""

import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponseNotFound
from django.views.decorators.http import require_safe

ASSET_CACHE = "public, max-age=31536000, immutable"
NO_CACHE = "no-cache"

# Explicit types: on Windows, mimetypes reads the registry, which can map .js to
# text/plain; a browser then refuses to run the module script.
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".map": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".txt": "text/plain; charset=utf-8",
}

NOT_BUILT_MESSAGE = (
    "Dashboard not available: the built files were not found. "
    "Run 'npm run build' in web/web-dashboard, or set DASHBOARD_DIST_DIR."
)


def _content_type(path):
    suffix = path.suffix.lower()
    if suffix in CONTENT_TYPES:
        return CONTENT_TYPES[suffix]
    guessed, _ = mimetypes.guess_type(path.name)
    return guessed or "application/octet-stream"


def _file_response(path, cache_control):
    response = FileResponse(open(path, "rb"), content_type=_content_type(path))
    response["Cache-Control"] = cache_control
    return response


def _is_unsafe(path):
    """True for any path that could step outside the dist folder."""
    if "\\" in path or ":" in path or "\x00" in path:
        return True
    return any(part == ".." for part in path.split("/"))


def _inside(dist, candidate):
    try:
        candidate.relative_to(dist)
        return True
    except ValueError:
        return False


@require_safe
def serve_dashboard(request, path=""):
    dist = Path(settings.DASHBOARD_DIST_DIR).resolve()
    index = dist / "index.html"
    if not index.is_file():
        return HttpResponseNotFound(NOT_BUILT_MESSAGE, content_type="text/plain; charset=utf-8")

    if _is_unsafe(path):
        return HttpResponseNotFound("Not found.", content_type="text/plain; charset=utf-8")

    is_asset = path == "assets" or path.startswith("assets/")

    if path:
        candidate = (dist / path).resolve()
        if not _inside(dist, candidate):
            return HttpResponseNotFound("Not found.", content_type="text/plain; charset=utf-8")
        if candidate.is_file():
            return _file_response(candidate, ASSET_CACHE if is_asset else NO_CACHE)

    if is_asset:
        # A missing hashed file must not be answered with HTML.
        return HttpResponseNotFound("Not found.", content_type="text/plain; charset=utf-8")

    # SPA fallback: the React router decides what to show.
    return _file_response(index, NO_CACHE)
