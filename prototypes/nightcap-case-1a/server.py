"""Web routes. Thin: read the request, call the game, return the answer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from game.flow import Game
from pydantic import BaseModel, Field

STATIC = Path(__file__).resolve().parent / "static"
NO_CACHE = {"Cache-Control": "no-store"}


class JoinBody(BaseModel):
    code: str
    name: str


class ActBody(BaseModel):
    token: str
    action: str
    data: dict[str, Any] = Field(default_factory=dict)


class FreshStatic(StaticFiles):
    async def get_response(self, path: str, scope: Any) -> Any:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-store"
        return response


def create_app(game: Game) -> FastAPI:
    app = FastAPI(title="Case 1a prototype", docs_url=None, redoc_url=None)

    @app.get("/")
    def phone_page() -> FileResponse:
        return FileResponse(STATIC / "phone.html", headers=NO_CACHE)

    @app.get("/tv")
    def tv_page() -> FileResponse:
        return FileResponse(STATIC / "tv.html", headers=NO_CACHE)

    @app.get("/api/tv")
    async def tv_state() -> JSONResponse:
        return JSONResponse(game.view(None), headers=NO_CACHE)

    @app.get("/api/me")
    async def phone_state(token: str) -> JSONResponse:
        return JSONResponse(game.view(token), headers=NO_CACHE)

    @app.post("/api/join")
    async def join(body: JoinBody) -> dict[str, Any]:
        token, error = game.join(body.code, body.name)
        if token is None:
            return {"ok": False, "error": error}
        return {"ok": True, "token": token}

    @app.post("/api/act")
    async def act(body: ActBody) -> dict[str, Any]:
        return game.act(body.token, body.action, **body.data)

    @app.post("/api/tv/skip")
    async def tv_skip(request: Request) -> dict[str, Any]:
        """The N key on the TV page. Only the PC itself may use it."""
        host = request.client.host if request.client else ""
        if host not in ("127.0.0.1", "::1", "localhost"):
            return {"ok": False, "error": "Only from the PC."}
        game.skip()
        return {"ok": True}

    app.mount("/static", FreshStatic(directory=STATIC), name="static")
    return app
