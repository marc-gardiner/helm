# Vendored files

The UI's only third-party file. Served from this server; never fetched at run time.

| File | Version | Downloaded from | sha256 |
|---|---|---|---|
| `mermaid.min.js` | mermaid 11.12.0 (IIFE build, `window.mermaid`) | `https://cdnjs.cloudflare.com/ajax/libs/mermaid/11.12.0/mermaid.min.js`, 2026-11-30 | `07e37dfa97b337ccc85365d57eddf99b9706f09db3b59b260d0333b23b343c4b` |

`tests/ui/` fails if the file's hash differs from this table. The file contains URL
strings (XML namespaces such as `http://www.w3.org/2000/svg`, links in error messages);
it makes no request, and the page's CSP (`default-src 'self'`) would block one. The
no-URL test over `ui/static/` skips this folder for that reason.

To upgrade: download the new exact version from cdnjs, update this table, run the UI
tests, and check a report with a diagram renders.
