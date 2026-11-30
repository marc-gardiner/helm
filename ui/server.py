#!/usr/bin/env python3
"""Helm's local UI: a web page over the reports, figures, sources and skills that already exist.

    python ui/server.py [--config PATH] [--port N] [--no-browser] [--smoke]

Binds 127.0.0.1 only (never another address; there is no option for it), opens the
browser at a URL carrying a token made at start-up (valid until the server stops), and serves the screens in ui/static/ with the JSON API
in ui/helm_ui/. The config is picked as CLAUDE.md's resolution rule says (--config, else
HELM_CONFIG, else helm.config.local.toml, else the example). The file is fixed until restart; its contents are re-read when it changes.

The UI computes no numbers: every figure comes from a script's --json/--fact or a
report's Figures table. It writes only under <output_dir>/.helm-ui/ and makes no
outbound connection. --smoke starts on a free port with the example config and a temp
output_dir holding copies of tests/baseline/*.md, calls every GET endpoint, and exits 0
when all answer. Standard library only. Spec: plans/helm-ui.md.
"""

import argparse
import http.server
from http import HTTPStatus
import json
import mimetypes
import shutil
import sys
import tempfile
import threading
import traceback
import urllib.parse
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helm_ui import core  # noqa: E402
from helm_ui.core import HttpError, Request, Response, Stream  # noqa: E402
from helm_ui.security import AUTH_MESSAGE, HEADERS, TOKEN_HEADER, Guard  # noqa: E402

MAX_BODY = 1_000_000
TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".html": "text/html; charset=utf-8", ".svg": "image/svg+xml", ".json": "application/json; charset=utf-8",
         ".png": "image/png", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8"}


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, ctx, port=0, token=None, quiet=True):
        super().__init__(("127.0.0.1", port), Handler)
        self.ctx, self.quiet = ctx, quiet
        self.guard = Guard(self.server_address[1], token)


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "helm-ui"
    sys_version = ""

    def log_message(self, fmt, *args):  # never log a URL (it may carry the token)
        if not self.server.quiet:
            path = (getattr(self, "path", "") or "").split("?")[0]
            sys.stderr.write(f"{getattr(self, 'command', '')} {path} {args[1] if len(args) > 1 else ''}\n")

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def do_OPTIONS(self):
        self.dispatch("OPTIONS")

    def do_HEAD(self):
        self.dispatch("HEAD")

    do_PUT = do_DELETE = do_PATCH = do_HEAD

    def send_error(self, code, message=None, explain=None):
        """http.server's own errors (a bad request line, a too-long URL, too many headers) are
        sent before dispatch runs: give them the same headers and JSON body as every other answer."""
        self.close_connection = True
        if self.request_version in ("", "HTTP/0.9"):
            self.request_version = "HTTP/1.0"  # an unparsed request line: still send the headers
        try:
            self.send_json_error(code, message or HTTPStatus(code).phrase)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, ValueError):
            pass

    # -- the guard --

    def drain_body(self):
        """Read and drop a request body we refused before reading. Closing a socket with unread
        data makes Windows send a reset, which can reach the client before our answer does."""
        self.close_connection = True
        raw = (self.headers.get("Content-Length") or "0").strip() if self.headers else "0"
        if raw.isdigit() and 0 < int(raw) <= MAX_BODY:
            try:
                self.rfile.read(int(raw))
            except OSError:
                pass

    def dispatch(self, method):
        guard, ctx = self.server.guard, self.server.ctx
        self._body_read = False
        try:
            if not guard.host_ok(self.headers):
                raise HttpError(403, "wrong Host")
            if not guard.fetch_site_ok(self.headers):
                raise HttpError(403, "cross-site request refused")
            if self.headers.get("Origin") is not None and not guard.origin_ok(self.headers):
                raise HttpError(403, "cross-site request refused")
            if method == "OPTIONS":
                raise HttpError(403, "no cross-origin requests (no CORS)")
            if method not in ("GET", "POST"):
                raise HttpError(405, "method not allowed")
            if "\x00" in self.path or "%00" in self.path:
                raise HttpError(404, "not found")
            url = urllib.parse.urlsplit(self.path)
            path = urllib.parse.unquote(url.path)
            query = {k: v[0] for k, v in urllib.parse.parse_qs(url.query, keep_blank_values=True).items()}
            if not path.startswith("/api/"):
                # static files: the page, its scripts and styles; no data, so no token needed.
                # The page reads ?token= itself (static/lib.js) and sends it as a header.
                if method != "GET":
                    raise HttpError(405, "method not allowed")
                return self.send_static(path)
            if not guard.header_ok(self.headers):
                raise HttpError(403, AUTH_MESSAGE)
            if method == "POST" and not guard.origin_ok(self.headers):
                raise HttpError(403, "cross-site request refused")
            body = b""
            if method == "POST":
                raw = (self.headers.get("Content-Length") or "0").strip()
                if not raw.isdigit():
                    raise HttpError(400, "bad Content-Length")
                n = int(raw)
                if n > MAX_BODY:
                    raise HttpError(413, "body too large")
                body = self.rfile.read(n) if n else b""
                self._body_read = True
            fn, params = core.find_route(method, path)
            result = fn(ctx, Request(method, path, query, params, body, self.headers))
            if isinstance(result, Stream):
                return self.send_stream(result)
            if not isinstance(result, Response):
                result = core.json_response(result)
            return self.send(result)
        except HttpError as e:
            if method != "GET" and not self._body_read:
                self.drain_body()  # refused before the body was read
            return self.send_json_error(e.status, e.message)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return None
        except Exception as e:  # noqa: BLE001  a bug in one endpoint must not kill the server
            if not self.server.quiet:
                traceback.print_exc()
            return self.send_json_error(500, f"{type(e).__name__}: {e}")

    # -- responses --

    def send(self, resp):
        self.send_response(resp.status)
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.send_header("Content-Type", resp.content_type)
        self.send_header("Content-Length", str(len(resp.body)))
        for k, v in resp.headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(resp.body)

    def send_json_error(self, status, message):
        self.send(Response(json.dumps({"error": message}).encode("utf-8"), status))

    def send_plain(self, status, message):
        self.send(Response(message.encode("utf-8"), status, "text/plain; charset=utf-8"))

    def send_static(self, path):
        rel = "index.html" if path in ("/", "/index.html") else path.lstrip("/")
        if rel.startswith("static/"):
            rel = rel[len("static/"):]
        f = (core.STATIC / rel).resolve()
        if core.STATIC.resolve() not in f.parents or not f.is_file():
            raise HttpError(404, "not found")
        ctype = TYPES.get(f.suffix.lower()) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        self.send(Response(f.read_bytes(), 200, ctype))

    def send_stream(self, stream):
        self.send_response(200)
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            for event, data in stream.events:
                chunk = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"
                self.wfile.write(chunk.encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        self.close_connection = True


def make_server(ctx, port=0, token=None, quiet=True):
    core.load_modules()
    return Server(ctx, port, token, quiet)


# -- smoke ---------------------------------------------------------------------

def smoke_config(folder):
    """The example config with output_dir set to `folder`/out, holding copies of tests/baseline/*.md."""
    out = Path(folder) / "out"
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted((core.REPO / "tests" / "baseline").glob("*.md")):
        shutil.copy2(f, out / f.name)
    text = core.cc.EXAMPLE_CONFIG.read_text(encoding="utf-8")
    lines = [f"output_dir = '{out.as_posix()}'" if l.startswith("output_dir") else l for l in text.splitlines()]
    cfg = Path(folder) / "smoke.config.toml"
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return cfg


class Client:
    """A tiny HTTP client for --smoke and the tests: sends the token as the X-Helm-Token header,
    as the page does (static/lib.js). auth=False leaves it off."""

    def __init__(self, server):
        import http.client
        self._hc = http.client
        self.server = server
        self.host = f"127.0.0.1:{server.server_address[1]}"
        self.token = server.guard.token

    def request(self, method, path, body=None, headers=None, auth=True):
        conn = self._hc.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=120)
        h = {"Host": self.host}
        if auth:
            h[TOKEN_HEADER] = self.token
        if method == "POST":
            h["Origin"] = f"http://{self.host}"
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        data = json.dumps(body).encode("utf-8") if isinstance(body, (dict, list)) else body
        conn.request(method, path, body=data, headers=h)
        r = conn.getresponse()
        out = (r.status, dict(r.getheaders()), r.read())
        conn.close()
        return out

    def get_json(self, path):
        status, _, body = self.request("GET", path)
        return status, json.loads(body.decode("utf-8")) if body else None


def smoke_paths(ctx):
    paths = []
    for method, pat, _fn, examples in core.ROUTES:
        if method != "GET":
            continue
        if pat.groups == 0:
            paths.append(pat.pattern)
        elif examples:
            paths.extend(examples(ctx))
    return paths


def smoke():
    with tempfile.TemporaryDirectory(prefix="helm-ui-smoke-") as tmp:
        ctx = core.Context(str(smoke_config(tmp)))
        server = make_server(ctx)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            client = Client(server)
            failed = 0
            status, _, body = client.request("GET", "/")
            print(f"{'ok  ' if status == 200 else 'FAIL'} GET / ({status})")
            failed += status != 200
            for path in smoke_paths(ctx):
                status, data = client.get_json(path)
                ok = status == 200 and data is not None
                failed += not ok
                print(f"{'ok  ' if ok else 'FAIL'} GET {path} ({status})"
                      + ("" if ok else f": {(data or {}).get('error', '')}"))
        finally:
            server.shutdown()
            server.server_close()
        print(f"\nsmoke: {'FAILED ' + str(failed) if failed else 'all endpoints answered'}")
        return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Helm's local UI (127.0.0.1 only).")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--port", type=int, default=0, help="port on 127.0.0.1 (default: a free one)")
    ap.add_argument("--no-browser", action="store_true", help="print the URL instead of opening a browser")
    ap.add_argument("--smoke", action="store_true", help="start, call every GET endpoint, exit")
    ap.add_argument("--verbose", action="store_true", help="log each request (paths only)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if args.smoke:
        return smoke()
    ctx = core.Context(args.config)
    server = make_server(ctx, args.port, quiet=not args.verbose)
    url = server.guard.url()
    print(f"Helm UI · config {ctx.label} · as of {ctx.today.isoformat()}"
          + (" · REAL DATA" if ctx.real_data else ""))
    print(f"Open: {url}")
    print("Ctrl+C stops it.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
