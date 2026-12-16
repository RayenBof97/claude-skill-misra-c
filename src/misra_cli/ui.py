"""A local web UI: browse the rule set, run a check, export a matrix.

Serves one page from loopback only, with a random token in the URL, so a web page
you happen to have open cannot drive it. Stdlib only - no server framework.
"""
from __future__ import annotations

import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import check, report, rules

PAGE = Path(__file__).parent / "data" / "ui.html"
MAX_BODY = 64 * 1024


class Handler(BaseHTTPRequestHandler):
    token = ""

    def log_message(self, *args):  # quiet: the page is chatty and local
        pass

    # -- plumbing ---------------------------------------------------------
    def _send(self, status: int, body: bytes, content_type: str, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status: int = 200):
        self._send(status, json.dumps(payload).encode(), "application/json")

    def _authorised(self, query: dict) -> bool:
        """Loopback plus a per-run token: a page from elsewhere cannot drive this."""
        if self.headers.get("X-Misra-Token") == self.token:
            return True
        return query.get("t", [""])[0] == self.token

    # -- routes -----------------------------------------------------------
    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path in ("/", "/index.html"):
            if not self._authorised(query):
                self._send(403, b"Bad or missing token. Reopen the URL misra printed.",
                           "text/plain; charset=utf-8")
                return
            html = PAGE.read_text(encoding="utf-8").replace("__TOKEN__", self.token)
            self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            return

        if not self._authorised(query):
            self._json({"error": "forbidden"}, 403)
            return

        try:
            if url.path == "/api/meta":
                db = rules.database()
                self._json(
                    {
                        "editions": {
                            e: {
                                "rules": len(db[e]["rules"]),
                                "directives": len(db[e]["directives"]),
                            }
                            for e in rules.EDITIONS
                        },
                        "default_edition": rules.DEFAULT_EDITION,
                        "categories": list(rules.CATEGORIES),
                        "cppcheck": self._cppcheck_status(),
                    }
                )
            elif url.path == "/api/rules":
                self._json(
                    rules.find(
                        query.get("edition", [rules.DEFAULT_EDITION])[0],
                        (query.get("category", [""])[0] or None),
                        (query.get("grep", [""])[0] or None),
                        query.get("kind", ["all"])[0],
                    )
                )
            elif url.path in ("/api/matrix", "/api/gep"):
                edition = query.get("edition", [rules.DEFAULT_EDITION])[0]
                fmt = query.get("format", ["md"])[0]
                gep = url.path == "/api/gep"
                text = (report.enforcement_plan if gep else report.matrix)(edition, fmt)
                stem = "enforcement-plan" if gep else "compliance-summary"
                name = f"misra-c-{edition}-{stem}.{'csv' if fmt == 'csv' else 'md'}"
                self._send(
                    200,
                    text.encode("utf-8"),
                    "text/csv" if fmt == "csv" else "text/markdown",
                    {"Content-Disposition": f'attachment; filename="{name}"'},
                )
            else:
                self._json({"error": "not found"}, 404)
        except rules.MisraError as exc:
            self._json({"error": str(exc)}, 400)

    def do_POST(self):
        url = urlparse(self.path)
        if not self._authorised(parse_qs(url.query)):
            self._json({"error": "forbidden"}, 403)
            return
        if url.path != "/api/check":
            self._json({"error": "not found"}, 404)
            return

        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self._json({"error": "request too large"}, 413)
            return
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._json({"error": "bad JSON"}, 400)
            return

        paths = [p for p in body.get("paths", []) if p.strip()]
        if not paths:
            self._json({"error": "give at least one file or folder"}, 400)
            return
        try:
            findings, notes = check.run(
                paths,
                body.get("edition") or rules.DEFAULT_EDITION,
                body.get("categories") or None,
            )
        except rules.MisraError as exc:
            self._json({"error": str(exc)}, 400)
            return
        self._json({"findings": findings, "notes": notes, "compliance_claim": False})

    @staticmethod
    def _cppcheck_status() -> dict:
        try:
            exe = check.find_cppcheck()
        except rules.MisraError as exc:
            return {"ok": False, "detail": str(exc)}
        return {"ok": True, "detail": check.version(exe)}


def serve(port: int = 0, open_browser: bool = True) -> int:
    Handler.token = secrets.token_urlsafe(16)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{server.server_port}/?t={Handler.token}"
    # flush: stdout is block-buffered when piped, and the URL is the whole point
    print(f"misra ui on {url}\nPress Ctrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.3, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
    return 0
