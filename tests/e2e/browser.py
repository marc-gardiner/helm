"""A headless Chrome/Edge driven over the DevTools protocol, standard library only (not a test file).

Used by tests/e2e/ to prove the UI works end to end in a real browser: the real server
process, the real page, its JavaScript, and the clicks a person would make.

    with Browser() as b:
        b.go(url)
        b.wait_text("What needs attention")
        b.click_text("Reports")
        assert not b.errors

`find_browser()` returns None when neither Chrome nor Edge is installed; the tests then
skip with that reason. Only loopback connections are made (the browser's DevTools port
and the UI server).
"""

import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

CANDIDATES = [
    os.environ.get("HELM_E2E_BROWSER", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_browser():
    for c in CANDIDATES:
        if c and Path(c).is_file():
            return c
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return None


class WebSocket:
    """Just enough of RFC 6455 for one DevTools connection (client side, text frames)."""

    def __init__(self, url):
        assert url.startswith("ws://")
        host_port, _, path = url[5:].partition("/")
        host, _, port = host_port.partition(":")
        self.sock = socket.create_connection((host, int(port)), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET /{path} HTTP/1.1\r\nHost: {host_port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("DevTools closed the connection during the handshake")
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError(head.decode(errors="replace"))
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def send(self, text):
        data = text.encode()
        mask = os.urandom(4)
        n = len(data)
        header = bytes([0x81])
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("DevTools connection closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv(self):
        parts = []
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(n)
            op = b1 & 0x0F
            if op == 0x8:
                raise ConnectionError("DevTools closed the connection")
            if op in (0x9, 0xA):  # ping / pong
                continue
            parts.append(payload)
            if b1 & 0x80:
                return b"".join(parts).decode("utf-8", "replace")

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class Browser:
    """One headless browser with one page. `errors` collects uncaught exceptions, console errors
    and failed requests (HTTP >= 400) seen on the page."""

    def __init__(self, path=None):
        self.path = path or find_browser()
        if not self.path:
            raise RuntimeError("no Chrome or Edge found (set HELM_E2E_BROWSER)")
        self.errors, self.console, self._id, self.events = [], [], 0, []

    def __enter__(self):
        self.profile = tempfile.mkdtemp(prefix="helm-e2e-browser-")
        self.proc = subprocess.Popen(
            [self.path, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
             "--disable-extensions", "--disable-background-networking", "--disable-component-update",
             "--disable-sync", "--metrics-recording-only", "--no-proxy-server", "--remote-debugging-port=0",
             f"--user-data-dir={self.profile}", "--window-size=1400,1000", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = Path(self.profile) / "DevToolsActivePort"
        end = time.time() + 30
        text = ""
        while not text.strip():
            try:
                text = port_file.read_text() if port_file.exists() else ""
            except PermissionError:  # Windows: the browser still has it open for writing
                text = ""
            if not text.strip():
                if time.time() > end:
                    raise RuntimeError("the browser did not open its DevTools port")
                time.sleep(0.1)
        port = int(text.splitlines()[0])
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=30) as r:
            pages = [t for t in json.load(r) if t.get("type") == "page"]
        self.ws = WebSocket(pages[0]["webSocketDebuggerUrl"])
        for method in ("Runtime.enable", "Page.enable", "Network.enable", "Log.enable"):
            self.call(method)
        return self

    def __exit__(self, *exc):
        try:
            self.ws.close()
        finally:
            self.proc.kill()
            self.proc.wait(timeout=30)
            shutil.rmtree(self.profile, ignore_errors=True)

    # -- protocol --

    def call(self, method, **params):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})
            self._event(msg)

    def _event(self, msg):
        m, p = msg.get("method"), msg.get("params") or {}
        self.events.append(m)
        if m == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails") or {}
            self.errors.append("exception: " + ((d.get("exception") or {}).get("description") or d.get("text") or ""))
        elif m == "Runtime.consoleAPICalled":
            text = " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args") or [])
            self.console.append((p.get("type"), text))
            if p.get("type") == "error":
                self.errors.append("console.error: " + text)
        elif m == "Log.entryAdded":
            e = p.get("entry") or {}
            if e.get("level") == "error":
                self.errors.append(f"log: {e.get('text')} {e.get('url', '')}")
        elif m == "Network.responseReceived":
            r = p.get("response") or {}
            if r.get("status", 0) >= 400:
                self.errors.append(f"HTTP {r.get('status')} {r.get('url')}")

    def pump(self, seconds=0.2):
        """Read events for a moment (so errors arrive) without sending anything."""
        end = time.time() + seconds
        self.ws.sock.settimeout(0.05)
        try:
            while time.time() < end:
                try:
                    self._event(json.loads(self.ws.recv()))
                except (socket.timeout, TimeoutError):
                    pass
        finally:
            self.ws.sock.settimeout(60)

    # -- page helpers --

    def js(self, expr, await_promise=True):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_promise)
        if r.get("exceptionDetails"):
            raise RuntimeError(f"JS failed: {expr[:120]}: {r['exceptionDetails'].get('text')}")
        return (r.get("result") or {}).get("value")

    def go(self, url):
        self.call("Page.navigate", url=url)
        self.wait(lambda: self.js("document.readyState") == "complete", what="page load")

    def hash(self, h):
        self.js(f"location.hash = {json.dumps(h)}")

    def text(self, selector="body"):
        return self.js(f"(document.querySelector({json.dumps(selector)}) || {{}}).innerText || ''")

    def wait(self, fn, timeout=60, what="condition"):
        end = time.time() + timeout
        last = None
        while time.time() < end:
            try:
                if fn():
                    return True
            except RuntimeError as e:
                last = e
            self.pump(0.2)
        raise AssertionError(f"timed out after {timeout}s waiting for {what}" + (f" ({last})" if last else ""))

    def wait_text(self, needle, selector="body", timeout=60):
        self.wait(lambda: needle in self.text(selector), timeout, f"text {needle!r}")

    def count(self, selector):
        return self.js(f"document.querySelectorAll({json.dumps(selector)}).length")

    def click_text(self, text, selector="a, button"):
        """Click the first visible element matching `selector` whose text is `text` (exact, trimmed)."""
        ok = self.js(f"""(() => {{
          const want = {json.dumps(text)};
          const els = [...document.querySelectorAll({json.dumps(selector)})]
            .filter(e => e.innerText.trim() === want && e.offsetParent !== null);
          if (!els.length) return false;
          els[0].click();
          return true;
        }})()""")
        if not ok:
            raise AssertionError(f"no clickable {selector} with text {text!r}")
        self.pump(0.3)

    def click(self, selector):
        ok = self.js(f"(() => {{ const e = document.querySelector({json.dumps(selector)}); if (!e) return false; e.click(); return true; }})()")
        if not ok:
            raise AssertionError(f"nothing matches {selector}")
        self.pump(0.3)

    def fill(self, selector, value):
        ok = self.js(f"""(() => {{ const e = document.querySelector({json.dumps(selector)}); if (!e) return false;
          e.value = {json.dumps(value)}; e.dispatchEvent(new Event('input', {{bubbles: true}}));
          e.dispatchEvent(new Event('change', {{bubbles: true}})); return true; }})()""")
        if not ok:
            raise AssertionError(f"nothing matches {selector}")

    def viewport(self, width=None, height=1000, dark=None):
        """Emulate a window `width` px wide (None: back to the real window), and the dark or light
        colour scheme (None: the system's)."""
        if width is None:
            self.call("Emulation.clearDeviceMetricsOverride")
        else:
            self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1,
                      mobile=width < 600)
        scheme = "" if dark is None else ("dark" if dark else "light")
        self.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": scheme}])

    def screenshot(self, path):
        data = self.call("Page.captureScreenshot", format="png")["data"]
        Path(path).write_bytes(base64.b64decode(data))
        return path


def start_server(config, env=None, port=0):
    """Start the real `python ui/server.py --no-browser` process; returns (proc, url with token)."""
    repo = Path(__file__).resolve().parents[2]
    proc = subprocess.Popen([sys.executable, "-u", str(repo / "ui" / "server.py"), "--no-browser", "--config", str(config),
                             "--port", str(port)], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", env=env)
    end = time.time() + 60
    lines = []
    while time.time() < end:
        line = proc.stdout.readline()
        if not line:
            break
        lines.append(line)
        if line.startswith("Open: "):
            return proc, line.split("Open: ", 1)[1].strip()
    proc.kill()
    raise RuntimeError("the UI server did not print its URL:\n" + "".join(lines))
