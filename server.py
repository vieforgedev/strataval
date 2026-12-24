#!/usr/bin/env python3
"""Hardened zero-dependency HTTP server for StrataVal Tactical Map Workbench."""

from __future__ import annotations

import argparse
import json
import mimetypes
import signal
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from core.antistrat_engine import build_anti_strat_plan, render_markdown_briefing
from core.data_store import StrataValStore
from core.operator_engine import summarize_operator_profile
from core.utility_engine import query_utility_insights

REPO_ROOT = Path(__file__).resolve().parent
WEB_DIR = REPO_ROOT / "web"

ALLOWED_SIDES = {"ALL", "attacker", "defender"}
ALLOWED_PHASES = {"ALL", "0-20s", "20-40s", "40s+"}
ALLOWED_CATEGORIES = {"ALL", "PLACEABLE", "RECON", "SMOKE", "STALL", "FLASH", "MOBILITY", "OTHER"}
ALLOWED_WEAPONS = {"operator", "odin", "all"}
ALLOWED_MODES = {"opponent", "self_c9", "self_c9_gc"}
MAX_PARAM_LEN = 80

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")


def _clean_param(qs: dict[str, list[str]], key: str, default: str = "ALL") -> str:
    vals = qs.get(key)
    if not vals:
        return default
    raw = vals[0].strip()
    if not raw or len(raw) > MAX_PARAM_LEN:
        return default
    # Strip control characters defensively
    return "".join(ch for ch in raw if ch >= " " and ch != "\x7f")


class StrataValApp:
    """Shared thread-safe application context."""

    def __init__(self, core_dir: Path | None = None) -> None:
        self.store = StrataValStore(core_dir=core_dir)
        self.version = "1.0.0"
        self._cache_lock = threading.Lock()
        self._scout_cache: dict[tuple[tuple[str, str], ...], dict[str, Any]] = {}

    def evaluate_scout(self, params: dict[str, str]) -> dict[str, Any]:
        cache_key = tuple(sorted(params.items()))
        with self._cache_lock:
            cached = self._scout_cache.get(cache_key)
            if cached is not None:
                return cached
        mode = params.get("mode", "opponent")
        if mode not in ALLOWED_MODES:
            mode = "opponent"
        team = params.get("team", "ALL")
        if mode == "self_c9":
            team = "Cloud9"
        elif mode == "self_c9_gc":
            team = "Cloud9 GC"

        map_name = params.get("map", "ascent").lower()
        if map_name != "all" and map_name not in self.store.maps_raw:
            map_name = "ascent" if "ascent" in self.store.maps_raw else (next(iter(self.store.maps_raw), "ALL"))
        map_filter = "ALL" if map_name == "all" else map_name

        side = params.get("side", "ALL")
        if side not in ALLOWED_SIDES:
            side = "ALL"
        phase = params.get("phase", "ALL")
        if phase not in ALLOWED_PHASES:
            phase = "ALL"
        category = params.get("category", "ALL").upper()
        if category not in ALLOWED_CATEGORIES:
            category = "ALL"
        weapon = params.get("weapon", "operator").lower()
        if weapon not in ALLOWED_WEAPONS:
            weapon = "operator"

        agent = params.get("agent", "ALL")
        player = params.get("player", "ALL")
        ability = params.get("ability", "ALL")
        division = params.get("division", "ALL")

        t0 = time.monotonic()
        util = query_utility_insights(
            self.store.utility_records,
            team=team,
            map_name=map_filter,
            side=side,
            phase=phase,
            category=category,
            agent=agent,
            player=player,
            ability=ability,
            division=division,
            grid_size=24,
            bandwidth=0.075,
            top_n=20,
        )
        op = summarize_operator_profile(
            self.store.operator_records,
            weapon=weapon,
            team=team,
            map_name=map_filter,
            side=side,
            player=player,
            agent=agent,
            division=division,
        )
        anti = build_anti_strat_plan(util, op, mode=mode, target_team=team)
        map_geo = self.store.get_map_geometry(map_filter if map_filter != "ALL" else "ascent")
        opts = self.store.filter_options(team=team, map_name=map_filter, division=division)
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)

        result = {
            "mode": mode,
            "latency_ms": latency_ms,
            "map_geometry": map_geo,
            "utility": util,
            "operator": op,
            "anti_strat": anti,
            "scoped_options": {
                "agents": opts["agents"],
                "players": opts["players"],
                "abilities": opts["abilities"],
            },
        }
        with self._cache_lock:
            if len(self._scout_cache) >= 256:
                self._scout_cache.clear()
            self._scout_cache[cache_key] = result
        return result


class HardenedThreadingHTTPServer(ThreadingHTTPServer):
    """Threading HTTP server hardened with Slowloris socket timeouts and safe daemon workers."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], handler_cls: type[BaseHTTPRequestHandler], app: StrataValApp) -> None:
        self.app = app
        super().__init__(server_address, handler_cls)

    def finish_request(self, request: Any, client_address: Any) -> None:
        request.settimeout(10.0)
        super().finish_request(request, client_address)


class StrataValHandler(BaseHTTPRequestHandler):
    """Serves static UI assets and strict read-only tactical JSON/Markdown APIs."""

    server: HardenedThreadingHTTPServer  # type: ignore[assignment]

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        sys.stderr.write(f"[StrataVal] {self.address_string()} - {format % args}\n")

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'",
        )

    def _send_bytes(self, status: int, content_type: str, body: bytes, extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self._security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", raw)

    def _serve_static(self, rel_path: str) -> None:
        clean = rel_path.lstrip("/") or "index.html"
        target = (WEB_DIR / clean).resolve()
        try:
            target.relative_to(WEB_DIR.resolve())
        except ValueError:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden path"})
            return
        if not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith(("text/", "application/javascript")):
            ctype = f"{ctype}; charset=utf-8"
        self._send_bytes(HTTPStatus.OK, ctype, target.read_bytes())

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query, keep_blank_values=False)

        if path in ("/health", "/api/health"):
            meta = self.server.app.store.meta
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "app": "strataval",
                    "version": self.server.app.version,
                    "games": meta.get("valid_games_scanned", 0),
                    "utility_records": meta.get("utility_records_kept", 0),
                    "operator_records": meta.get("operator_records_kept", 0),
                },
            )
            return

        if path == "/api/meta":
            opts = self.server.app.store.filter_options()
            self._send_json(
                HTTPStatus.OK,
                {
                    "version": self.server.app.version,
                    "meta": self.server.app.store.meta,
                    "options": opts,
                },
            )
            return

        if path in ("/api/scout", "/api/briefing.md"):
            params = {
                "mode": _clean_param(qs, "mode", "opponent"),
                "team": _clean_param(qs, "team", "ALL"),
                "map": _clean_param(qs, "map", "ascent"),
                "side": _clean_param(qs, "side", "ALL"),
                "phase": _clean_param(qs, "phase", "ALL"),
                "category": _clean_param(qs, "category", "ALL"),
                "agent": _clean_param(qs, "agent", "ALL"),
                "player": _clean_param(qs, "player", "ALL"),
                "ability": _clean_param(qs, "ability", "ALL"),
                "weapon": _clean_param(qs, "weapon", "operator"),
                "division": _clean_param(qs, "division", "ALL"),
            }
            data = self.server.app.evaluate_scout(params)
            if path == "/api/briefing.md":
                md = render_markdown_briefing(
                    utility_result=data["utility"],
                    operator_result=data["operator"],
                    anti_strat=data["anti_strat"],
                )
                safe_team = "".join(ch for ch in (params["team"] if params["mode"] == "opponent" else params["mode"]) if ch.isalnum() or ch in "-_") or "field"
                self._send_bytes(
                    HTTPStatus.OK,
                    "text/markdown; charset=utf-8",
                    md.encode("utf-8"),
                    extra_headers={"Content-Disposition": f'attachment; filename="strataval_briefing_{safe_team}.md"'},
                )
                return
            self._send_json(HTTPStatus.OK, data)
            return

        if path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown API endpoint"})
            return

        self._serve_static(path)

    def do_POST(self) -> None:  # noqa: N802
        self._send_json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "Read-only scouting API; use GET."})


def create_server(host: str = "127.0.0.1", port: int = 8098, core_dir: Path | None = None) -> tuple[HardenedThreadingHTTPServer, StrataValApp]:
    app = StrataValApp(core_dir=core_dir)
    srv = HardenedThreadingHTTPServer((host, port), StrataValHandler, app)
    return srv, app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="StrataVal VALORANT Tactical Map Workbench server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8098)
    args = parser.parse_args(argv)

    srv, app = create_server(host=args.host, port=args.port)
    stop_event = threading.Event()

    def _handle_sig(_sig: int, _frame: Any) -> None:
        stop_event.set()
        threading.Thread(target=srv.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, _handle_sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_sig)

    print(
        f"[StrataVal v{app.version}] Serving http://{args.host}:{srv.server_address[1]} "
        f"(games={app.store.meta.get('valid_games_scanned', 0)}, utility={len(app.store.utility_records)})",
        flush=True,
    )
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
