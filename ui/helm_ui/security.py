"""The request guard: loopback Host only, a per-session token in a header, same-origin only, strict headers.

plans/helm-ui.md, "Security and privacy". The browser is opened at /?token=<t>. The page
(static, no data) reads the token, keeps it in localStorage (scoped to this origin, so to
this port), strips it from the address bar, and sends it as the `X-Helm-Token` header on
every /api request. No cookie is used: cookies are scoped by host, not port, so a cookie
for 127.0.0.1 would reach every other server on 127.0.0.1, and SameSite would not stop a
page on another local port (it is the same site).

Every /api request needs the header (constant-time compare). Any request whose
`Sec-Fetch-Site` is present and not `same-origin`/`none` gets 403, so a page on another
origin can't make the browser call the API (or load anything else) here. A Host other
than 127.0.0.1:<port> or localhost:<port> gets 403 (DNS rebinding); an Origin that isn't
this server gets 403, and every POST needs one. OPTIONS (a CORS preflight) gets 403. No
CORS headers are ever sent. Static files carry no data and load without the token.
"""

import hmac
import secrets

TOKEN_HEADER = "X-Helm-Token"
AUTH_MESSAGE = "Open the link `python ui/server.py` printed (it has a one-time token)"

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

SAME_ORIGIN_FETCH = {"same-origin", "none"}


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
        """Constant-time compare of bytes (a str compare raises on non-ASCII text)."""
        if not isinstance(value, str) or not value:
            return False
        return hmac.compare_digest(value.strip().encode("utf-8", "surrogateescape"), self.token.encode("ascii"))

    def header_ok(self, headers):
        return self.token_ok(headers.get(TOKEN_HEADER))

    def fetch_site_ok(self, headers):
        """Sec-Fetch-Site, when the browser sends it, must say the request came from this page
        (same-origin) or from the person (none: typed, bookmarked, opened from the terminal)."""
        site = headers.get("Sec-Fetch-Site")
        return site is None or site.strip().lower() in SAME_ORIGIN_FETCH

    def origin_ok(self, headers):
        return (headers.get("Origin") or "").strip().lower() in self.origins
