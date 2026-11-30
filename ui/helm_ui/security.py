"""The request guard: loopback Host only, a per-session token cookie, same-origin POSTs, strict headers.

plans/helm-ui.md, "Security and privacy". The browser is opened at /?token=<t>; the
server swaps the token for an HttpOnly, SameSite=Strict cookie and redirects to strip it.
Every other request without that cookie gets 403. A Host other than 127.0.0.1:<port> or
localhost:<port> gets 403 (DNS rebinding); a POST whose Origin isn't this server gets 403
(cross-site requests). No CORS headers are ever sent.
"""

import hmac
import secrets
from http.cookies import CookieError, SimpleCookie

COOKIE = "helm_ui"

# Mermaid writes <style> into the SVGs it draws, so styles allow 'unsafe-inline'; nothing
# else does. default-src 'self' keeps every fetch, image and font on this server.
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; "
       "frame-ancestors 'none'")

HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
}


class Guard:
    def __init__(self, port, token=None):
        self.port = port
        self.token = token or secrets.token_urlsafe(32)
        self.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.origins = {f"http://{h}" for h in self.hosts}

    def url(self):
        return f"http://127.0.0.1:{self.port}/?token={self.token}"

    def host_ok(self, headers):
        return (headers.get("Host") or "").strip().lower() in self.hosts

    def token_ok(self, value):
        return bool(value) and hmac.compare_digest(str(value), self.token)

    def cookie_ok(self, headers):
        raw = headers.get("Cookie")
        if not raw:
            return False
        try:
            jar = SimpleCookie()
            jar.load(raw)
        except CookieError:
            return False
        morsel = jar.get(COOKIE)
        return morsel is not None and self.token_ok(morsel.value)

    def origin_ok(self, headers):
        return (headers.get("Origin") or "").strip().lower() in self.origins

    def set_cookie(self):
        return f"{COOKIE}={self.token}; HttpOnly; SameSite=Strict; Path=/"
