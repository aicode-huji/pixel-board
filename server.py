"""The web server: python3 server.py [port]"""

from __future__ import annotations

import errno
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from typing import Any

from game import Game

WEB = Path(__file__).parent / "web"
LOG = Path(__file__).parent / "paint.log"
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}
game = Game()
lock = Lock()


def write_log(entry: dict[str, Any]) -> None:
    with LOG.open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")
        log.flush()
        os.fsync(log.fileno())


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: Any, kind: str = "application/json") -> None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path == "/api/board":
            with lock:
                return self.send(200, game.view())
        file = WEB / ("index.html" if self.path == "/" else self.path.lstrip("/"))
        if file.parent == WEB and file.is_file():
            return self.send(200, file.read_bytes(), TYPES.get(file.suffix, "application/octet-stream"))
        return self.send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/api/paint":
            return self.send(404, {"error": "not found"})
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        player = body["tab"] + "/" + body["name"]
        name, x, y, color = body["name"], body["x"], body["y"], body["color"]
        with lock:
            refused = game.start(player, name, x, y)
        if not refused:
            write_log({"name": name, "x": x, "y": y, "color": color})
            with lock:
                refused = game.finish(name, x, y, color)
        return self.send(409 if refused else 200, {"error": refused} if refused else {"ok": True})

    def log_message(self, format: str, *args: Any) -> None:
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    try:
        web = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as e:
        if e.errno != errno.EADDRINUSE:
            raise
        sys.exit(
            f"Port {port} is taken. Perhaps the board already runs in another terminal. "
            f"To use another port: python3 server.py {port + 2}"
        )
    print(f"The board is at http://localhost:{port}  (Ctrl+C stops it)", flush=True)
    web.serve_forever()
