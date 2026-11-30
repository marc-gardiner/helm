"""UI task 1.1: the server skeleton's security rules (plans/helm-ui.md, "Security and privacy")."""

import hashlib
import json
import re
import socket
import subprocess
import sys
import unittest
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

    def test_token_swapped_for_cookie(self):
        status, headers, _ = self.c.request("GET", f"/?token={self.srv.server.guard.token}", cookie=False)
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/")
        cookie = headers["Set-Cookie"]
        for part in ("HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(part, cookie)

    def test_bad_token_403(self):
        status, _, _ = self.c.request("GET", "/?token=nope", cookie=False)
        self.assertEqual(status, 403)

    def test_no_cookie_403(self):
        for path in ("/", "/api/meta", "/static/app.js"):
            status, _, _ = self.c.request("GET", path, cookie=False)
            self.assertEqual(status, 403, path)

    def test_wrong_cookie_403(self):
        status, _, _ = self.c.request("GET", "/api/meta", headers={"Cookie": "helm_ui=wrong"}, cookie=False)
        self.assertEqual(status, 403)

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
