"""Web server: every game's API plus the built Svelte app, opened in the browser.

uv run playroom            # starts on http://127.0.0.1:8765 and opens it
"""

from __future__ import annotations

import argparse
import threading
import webbrowser
from collections.abc import Awaitable, Callable
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from playroom.core.web import make_router
from playroom.games import GAMES

FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"

app = FastAPI(title="Playroom")


@app.middleware("http")
async def always_check_for_a_new_page(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Make browsers ask for the page each time, so a new build shows up on reload.

    The page names its script and styles by content hash, so those can be cached;
    only the page itself must never be served stale.
    """
    response = await call_next(request)
    if response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Cache-Control"] = "no-cache"
    return response


for game in GAMES.values():
    app.include_router(make_router(game))


@app.get("/api/games")
def games() -> list[dict]:
    """The games on the shelf."""
    return [{"key": game.key, "title": game.title} for game in GAMES.values()]


def _mount_frontend() -> None:
    """Serve the built Svelte app at /, or a friendly note if it isn't built."""
    if FRONTEND_DIST.exists():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
        return

    @app.get("/", response_class=HTMLResponse)
    def not_built() -> str:
        return "<h1>Playroom</h1><p>Build the games first: <code>cd frontend; npm install; npm run build</code></p>"


_mount_frontend()


def main() -> None:
    """Start the server and open the games in the default browser."""
    parser = argparse.ArgumentParser(description="Play the Playroom games in your browser.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}"
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    print(f"Playroom is running at {url}  (close this window to stop)")
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
