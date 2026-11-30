"""UI task 1.1: the server skeleton's security rules (plans/helm-ui.md, "Security and privacy")."""

import hashlib
import json
import re
import socket
import subprocess
import sys
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import REPO, Running, core, ui_server  # noqa: E402

STATIC = REPO / "ui" / "static"


class Guard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = Running().__enter__()
        cls.c = cls.srv.client

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__(None, None, None)

    def test_binds_loopback_only(self):
        self.assertEqual(self.srv.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.srv.server.socket.family, socket.AF_INET)

    # -- the token: an X-Helm-Token header on every /api request, never a cookie --
    # security.md #1: a cookie for 127.0.0.1 went to every other local port, and SameSite let a page
    # on another local port make Helm run figure scripts with a GET <img>.

    def token(self):
        return self.srv.server.guard.token

    def test_api_without_the_header_403(self):
        for path in ("/api/meta", "/api/figures", "/api/reports",
                     "/api/figures/run?script=flow-stats&args=%5B%5D"):
            status, _, body = self.c.request("GET", path, auth=False)
            self.assertEqual(status, 403, path)
            self.assertIn("python ui/server.py", json.loads(body)["error"])
        status, _, _ = self.c.request("POST", "/api/figures/run", body={"script": "flow-stats", "args": []}, auth=False)
        self.assertEqual(status, 403)

    def test_cookie_is_ignored(self):
        # the old session cookie, holding the right token, no longer gets in: only the header does
        for cookie in (f"helm_ui={self.token()}", f"helm-ui-token={self.token()}"):
            status, _, _ = self.c.request("GET", "/api/meta", headers={"Cookie": cookie}, auth=False)
            self.assertEqual(status, 403, cookie)

    def test_wrong_token_403_never_500(self):
        for value in ("wrong", "", " ", self.token()[:-1], self.token() + "x", "é" * 10):
            status, _, _ = self.c.request("GET", "/api/meta", headers={"X-Helm-Token": value}, auth=False)
            self.assertEqual(status, 403, repr(value))

    def test_no_response_sets_a_cookie(self):
        for path in ("/", f"/?token={self.token()}", "/api/meta", "/static/app.js"):
            _, headers, _ = self.c.request("GET", path)
            self.assertNotIn("Set-Cookie", headers, path)

    def test_static_files_load_without_the_token(self):
        # the page and its scripts hold no data; the page reads ?token= itself and sends the header
        for path in ("/", "/index.html", f"/?token={self.token()}", "/?token=anything", "/static/app.js",
                     "/static/lib.js", "/static/style.css", "/static/views/figures.js", "/static/favicon.svg"):
            status, _, _ = self.c.request("GET", path, auth=False)
            self.assertEqual(status, 200, path)

    def test_a_refused_post_answers_403_not_a_reset(self):
        # refused before its body is read: the server must read and drop the body, or Windows can
        # reset the connection and the client never sees the 403. The reset was intermittent (about
        # 1 run in 5 of test_security), so this is a stress guard, not a reliable reproduction.
        big = {"script": "flow-stats", "args": ["x" * 60000]}
        for _ in range(25):
            status, _, _ = self.c.request("POST", "/api/figures/run", body=big, headers={"Sec-Fetch-Site": "cross-site"})
            self.assertEqual(status, 403)

    def test_cross_site_fetch_refused(self):
        # what a browser sends for a request a page on another origin (another local port too) starts
        for site in ("cross-site", "same-site", "CROSS-SITE", "bogus"):
            for path in ("/api/meta", "/", "/static/app.js"):
                status, _, _ = self.c.request("GET", path, headers={"Sec-Fetch-Site": site})
                self.assertEqual(status, 403, (site, path))
            status, _, _ = self.c.request("POST", "/api/figures/run", body={"script": "flow-stats", "args": []},
                                          headers={"Sec-Fetch-Site": site})
            self.assertEqual(status, 403, site)
        for site in ("same-origin", "none"):
            status, _, _ = self.c.request("GET", "/api/meta", headers={"Sec-Fetch-Site": site})
            self.assertEqual(status, 200, site)

    def test_cross_origin_get_refused(self):
        status, _, _ = self.c.request("GET", "/api/meta", headers={"Origin": "http://127.0.0.1:1"})
        self.assertEqual(status, 403)

    def test_cross_site_img_cannot_run_a_figure(self):
        # the old attack: <img src="http://127.0.0.1:<helm>/api/figures/run?..."> on another local port
        args = urllib.parse.quote(json.dumps(["--release", "img-probe-xyz"]))
        path = f"/api/figures/run?script=release-readiness&args={args}"
        for headers, auth in (({"Sec-Fetch-Site": "same-site", "Sec-Fetch-Dest": "image"}, False),
                              ({"Sec-Fetch-Site": "same-site", "Sec-Fetch-Dest": "image"}, True),
                              ({"Cookie": f"helm_ui={self.token()}"}, False)):
            status, _, _ = self.c.request("GET", path, headers=headers, auth=auth)
            self.assertEqual(status, 403, headers)
        cache = self.srv.ctx.state_dir / "cache" / "figures"
        hits = [f for f in cache.glob("*.json") if "img-probe-xyz" in f.read_text(encoding="utf-8")] if cache.is_dir() else []
        self.assertEqual(hits, [], "a figure script ran")

    def test_options_preflight_403_no_cors(self):
        status, headers, _ = self.c.request("OPTIONS", "/api/meta", headers={
            "Origin": f"http://{self.c.host}", "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-helm-token"})
        self.assertEqual(status, 403)
        self.assertFalse([h for h in headers if h.lower().startswith("access-control-")])

    def test_other_methods_405(self):
        for method in ("PUT", "DELETE", "PATCH"):
            status, headers, _ = self.c.request(method, "/api/meta")
            self.assertEqual(status, 405, method)
            self.assertIn("Content-Security-Policy", headers)

    # -- security.md low rows that fall out of the guard --

    def raw(self, data, timeout=10):
        s = socket.create_connection(("127.0.0.1", self.srv.server.server_address[1]), timeout=timeout)
        s.sendall(data)
        out = b""
        try:
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                out += chunk
        except socket.timeout:
            out += b"<<TIMEOUT>>"
        s.close()
        return out

    def test_http_server_errors_carry_the_headers(self):
        # security.md #10: http.server's own 414/400/505 pages had no CSP, nosniff or X-Frame-Options
        for data in (b"GET /" + b"a" * 70000 + b" HTTP/1.1\r\nHost: evil.example\r\n\r\n",
                     b"garbage\r\n\r\n", b"GET / HTTP/9.9\r\nHost: x\r\n\r\n"):
            out = self.raw(data)
            head = out.split(b"\r\n\r\n", 1)[0].decode("latin-1")
            self.assertRegex(head, r"^HTTP/1\.[01] (400|414|505) ")
            for h in ("Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options"):
                self.assertIn(h, head, data[:20])
            self.assertNotIn("text/html", head)

    def test_bad_content_length_400(self):
        # security.md #11, #12: "abc" was a 500; -1 made rfile.read(-1) wait forever
        port = self.srv.server.server_address[1]
        for length in ("abc", "-1", "1e3"):
            out = self.raw((f"POST /api/figures/run HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                            f"Origin: http://127.0.0.1:{port}\r\nX-Helm-Token: {self.token()}\r\n"
                            f"Content-Length: {length}\r\n\r\n{{}}").encode(), timeout=10)
            self.assertNotIn(b"<<TIMEOUT>>", out, length)
            self.assertTrue(out.startswith(b"HTTP/1.0 400") or out.startswith(b"HTTP/1.1 400"), out[:60])

    def test_nul_in_path_404(self):
        # security.md #11: /static/x%00 was a 500
        for path in ("/static/x%00", "/static/app.js%00.css"):
            status, _, _ = self.c.request("GET", path)
            self.assertEqual(status, 404, path)

    def test_wrong_host_403(self):
        for host in ("evil.example:80", f"evil.example:{self.srv.server.server_address[1]}", "127.0.0.1"):
            status, _, _ = self.c.request("GET", "/api/meta", headers={"Host": host})
            self.assertEqual(status, 403, host)

    def test_localhost_host_ok(self):
        status, _, _ = self.c.request("GET", "/api/meta", headers={"Host": f"localhost:{self.srv.server.server_address[1]}"})
        self.assertEqual(status, 200)

    def test_post_needs_same_origin(self):
        # No POST route needs to exist: the Origin check runs before routing.
        status, _, _ = self.c.request("POST", "/api/meta", body={}, headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        status, _, _ = self.c.request("POST", "/api/meta", body={}, headers={"Origin": ""})
        self.assertEqual(status, 403)

    def test_headers(self):
        status, headers, _ = self.c.request("GET", "/api/meta")
        self.assertEqual(status, 200)
        csp = headers["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    def test_static_cannot_escape(self):
        for path in ("/static/../server.py", "/static/..%2Fserver.py", "/../helm.config.example.toml",
                     "/static/%2e%2e/%2e%2e/CLAUDE.md"):
            status, _, _ = self.c.request("GET", path)
            self.assertEqual(status, 404, path)

    def test_meta_shows_config(self):
        status, data = self.c.get_json("/api/meta")
        self.assertEqual(status, 200)
        self.assertEqual(data["config"]["today"], "2026-09-01")
        self.assertEqual(data["config"]["real_data"], [])
        self.assertIn("home", data["views"])

    def test_unknown_api_404(self):
        status, _ = self.c.get_json("/api/nope")
        self.assertEqual(status, 404)


class State(unittest.TestCase):
    def test_writes_only_under_helm_ui_and_never_md(self):
        with Running(reports=[]) as r:
            p = r.ctx.write_state("cache/x.json", {"a": 1})
            self.assertEqual(p.parent.parent, r.ctx.state_dir.resolve())
            self.assertEqual(r.ctx.read_state("cache/x.json"), {"a": 1})
            with self.assertRaises(ValueError):
                r.ctx.write_state("notes.md", {})
            with self.assertRaises(ValueError):
                r.ctx.write_state("../escape.json", {})

    def test_output_path_stays_inside(self):
        with Running() as r:
            for bad in ("../smoke.config.toml", "..\\smoke.config.toml", "/etc/passwd", "", ".helm-ui/x.json"):
                with self.assertRaises(core.HttpError):
                    r.ctx.output_path(bad)
            self.assertTrue(r.ctx.output_path("flow-audit.md").is_file())


class StaticFiles(unittest.TestCase):
    def test_no_external_urls_in_our_static_files(self):
        for f in STATIC.rglob("*"):
            if f.is_file() and "vendor" not in f.relative_to(STATIC).parts:
                # the SVG namespace is a name, never fetched; anything else is an external URL
                text = f.read_text(encoding="utf-8").replace('xmlns="http://www.w3.org/2000/svg"', "")
                self.assertIsNone(re.search(r"https?://", text), f"{f} names an external URL")

    def test_vendored_mermaid_matches_its_pinned_hash(self):
        readme = (STATIC / "vendor" / "README.md").read_text(encoding="utf-8")
        pinned = re.search(r"`mermaid\.min\.js`.*?`([0-9a-f]{64})`", readme).group(1)
        actual = hashlib.sha256((STATIC / "vendor" / "mermaid.min.js").read_bytes()).hexdigest()
        self.assertEqual(actual, pinned)


class NoNetwork(unittest.TestCase):
    def test_server_works_with_outbound_connections_blocked(self):
        real = socket.create_connection

        def loopback_only(address, *a, **k):
            if address[0] not in ("127.0.0.1", "localhost"):
                raise OSError(f"test: outbound connection to {address[0]} blocked")
            return real(address, *a, **k)

        socket.create_connection = loopback_only
        try:
            with Running() as r:
                for path in ui_server.smoke_paths(r.ctx):
                    status, _ = r.client.get_json(path)
                    self.assertEqual(status, 200, path)
        finally:
            socket.create_connection = real


class Smoke(unittest.TestCase):
    def test_smoke_mode_exits_0(self):
        r = subprocess.run([sys.executable, str(REPO / "ui" / "server.py"), "--smoke"], cwd=REPO,
                           capture_output=True, text=True, encoding="utf-8", timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        self.assertIn("all endpoints answered", r.stdout)


if __name__ == "__main__":
    unittest.main()
