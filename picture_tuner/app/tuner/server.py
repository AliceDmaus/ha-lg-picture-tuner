"""The web server: one page and a small JSON API for it. No password of its own: it answers only Home Assistant's Ingress."""
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

log = logging.getLogger("tuner")
WEB = Path(__file__).resolve().parent / "web"
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".png": "image/png"}
# What may be asked for, listed once: a path from the outside never becomes a file name.
FILES = {"/" + p.relative_to(WEB).as_posix(): (p, KINDS[p.suffix]) for p in WEB.rglob("*") if p.suffix in KINDS}
FILES["/"] = FILES["/index.html"]
MAX_BODY = 10_000
OWN_CLIENTS = ("172.30.32.2", "127.0.0.1")  # Home Assistant's Ingress, which has checked the login, and this container


def make_handler(home):
    class Handler(BaseHTTPRequestHandler):
        timeout = 30

        def reply(self, code, body, kind="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "max-age=86400" if kind == "image/png" else "no-store")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def refuse_stranger(self):
            if self.client_address[0] in OWN_CLIENTS:
                return False
            self.reply(403, {"ok": False, "error": "open this page through Home Assistant"})
            return True

        def do_GET(self):
            if self.refuse_stranger():
                return
            path, _, query = self.path.partition("?")
            if path in FILES:
                file, kind = FILES[path]
                return self.reply(200, file.read_bytes(), kind)
            if path == "/api/schema":
                return self.reply(200, home.schema())
            if path == "/api/state":
                return self.answer(lambda: home.state(parse_qs(query).get("tv", [None])[0]))
            self.reply(404, {"ok": False, "error": "not found"})

        do_HEAD = do_GET

        def do_POST(self):
            if self.refuse_stranger():
                return
            # Another site's page can send a form here, but not JSON without asking first.
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
                return self.reply(415, {"ok": False, "error": "send JSON"})
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 <= size <= MAX_BODY:
                    raise ValueError
                body = json.loads(self.rfile.read(size) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self.reply(400, {"ok": False, "error": "bad request"})
            tv = body.get("tv")
            calls = {
                "/api/set": lambda: home.app(tv).set(body.get("key"), body.get("value")),
                "/api/model": lambda: home.app(tv).set_model(body.get("model")),
                "/api/name": lambda: home.set_name(tv, body.get("name")),
                "/api/room": lambda: home.app(tv).set_room(body.get("room")),
                "/api/device": lambda: home.app(tv).set_device(body.get("id"), body.get("kind"), body.get("style")),
                "/api/lock": lambda: home.app(tv).set_lock(body.get("key"), body.get("locked")),
                "/api/preset": lambda: home.app(tv).preset(body.get("do"), body.get("name"), body.get("replace")),
                "/api/remove": lambda: home.remove(tv),
                "/api/find": lambda: home.find(),
                "/api/pair": lambda: home.pair(tv, body.get("ip"), body.get("new") is True),
                "/api/extra": lambda: home.app(tv).set_extras(body.get("values")),
                "/api/pass444": lambda: home.app(tv).set_pass444(body.get("id"), body.get("on")),
                "/api/perfect": lambda: home.app(tv).perfect(),
                "/api/input": lambda: home.app(tv).set_input(body.get("id"), body.get("icon"), body.get("label")),
                "/api/action": lambda: home.app(tv).action(body.get("action")),
                "/api/recommend/apply": lambda: home.app(tv).apply_advice(),
                "/api/recommend/undo": lambda: home.app(tv).undo_advice(),
            }
            if self.path not in calls:
                return self.reply(404, {"ok": False, "error": "not found"})
            self.answer(lambda: {"ok": True, **calls[self.path]()})

        def answer(self, work):
            try:
                result = work()
            except ValueError as e:
                return self.reply(400, {"ok": False, "error": str(e)})
            except Exception as e:
                log.warning("%s %s: %r", self.command, self.path, e)
                return self.reply(502, {"ok": False, "error": str(e) or type(e).__name__})
            self.reply(200, result)

        def log_message(self, fmt, *args):
            if self.command == "POST":
                log.info(fmt, *args)

    return Handler


def serve(home, port, address="0.0.0.0"):
    server = ThreadingHTTPServer((address, port), make_handler(home))
    server.daemon_threads = True
    return server
