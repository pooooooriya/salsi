"""Local web UI for سالسی — stdlib only, no pip deps.

    python3 -m salsi serve
    python3 -m salsi serve --port 8765
"""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from . import __version__
from .guards import Guards, available_domains
from .lexicon import DATA_DIR, Lexicon, load_curated
from .scan import LEVELS, ScanOptions, Scanner

UI_DIR = Path(__file__).parent / "ui"
CURATED_PATH = DATA_DIR / "curated.tsv"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


@lru_cache(maxsize=1)
def _lexicon() -> Lexicon:
    return Lexicon.load()


@lru_cache(maxsize=1)
def _curated() -> dict:
    return load_curated(CURATED_PATH)


def _scanner(level: str, domains: list[str] | None, topic: str | None) -> Scanner:
    guards = Guards.load(domains or [])
    return Scanner(
        _lexicon(),
        guards,
        _curated(),
        ScanOptions(level=level, topic=topic, markdown=True),
    )


class Handler(BaseHTTPRequestHandler):
    server_version = f"salsi-ui/{__version__}"

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write(f"  {self.address_string()}  {fmt % args}\n")

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: object) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(code, raw, "application/json; charset=utf-8")

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            page = (UI_DIR / "index.html").read_bytes()
            self._send(200, page, "text/html; charset=utf-8")
            return
        if path == "/api/info":
            lex = _lexicon()
            self._json(
                200,
                {
                    "version": __version__,
                    "headwords": len(lex),
                    "curated": len(_curated()),
                    "domains": available_domains(),
                    "levels": list(LEVELS),
                    "source": lex.meta.get("source", {}),
                },
            )
            return
        if path == "/api/domains":
            self._json(200, {"domains": available_domains()})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/api/scan":
            self._json(404, {"error": "not found"})
            return
        try:
            data = self._read_json()
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            self._json(400, {"error": f"bad json: {exc}"})
            return

        text = data.get("text")
        if not isinstance(text, str):
            self._json(400, {"error": "text is required"})
            return

        level = data.get("level") or "standard"
        if level not in LEVELS:
            self._json(400, {"error": f"level must be one of {LEVELS}"})
            return

        domains = data.get("domains") or []
        if isinstance(domains, str):
            domains = [domains]
        known = set(available_domains())
        bad = [d for d in domains if d not in known]
        if bad:
            self._json(400, {"error": f"unknown domain(s): {bad}"})
            return

        topic = data.get("topic") or None
        markdown = bool(data.get("markdown", True))

        scanner = _scanner(level, domains, topic)
        scanner.options.markdown = markdown
        findings = scanner.scan(text)
        self._json(
            200,
            {
                "count": len(findings),
                "level": level,
                "domains": domains,
                "findings": [f.to_dict() for f in findings],
                "meta": scanner.lexicon.meta,
            },
        )


def serve(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, *, open_browser: bool = True) -> int:
    if not (UI_DIR / "index.html").is_file():
        print(f"خطا: پروندهٔ رابط کاربری پیدا نشد: {UI_DIR / 'index.html'}", file=sys.stderr)
        return 2

    httpd = ThreadingHTTPServer((host, port), Handler)
    url = f"http://{host}:{port}/"
    print(f"سالسی UI  →  {url}", flush=True)
    print("  Ctrl+C برای توقف", flush=True)

    # Warm the lexicon after bind so a stuck load does not look like a hang
    # before the port is claimed.
    print("  بارگذاری واژه‌نامه…", flush=True)
    _lexicon()
    _curated()
    print("  آماده.", flush=True)

    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nمتوقف شد.", flush=True)
        return 0
    finally:
        httpd.server_close()
    return 0


def build_serve_parser(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("serve", help="رابط وب محلی")
    p.add_argument("--host", default=DEFAULT_HOST)
    p.add_argument("--port", type=int, default=DEFAULT_PORT)
    p.add_argument("--no-browser", action="store_true", help="مرورگر را باز نکن")
    p.set_defaults(func=lambda args: serve(args.host, args.port, open_browser=not args.no_browser))
