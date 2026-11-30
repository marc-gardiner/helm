"""Shared helpers for tests/ui/ (not a test file): a server on a free port with a temp output_dir."""

import shutil
import sys
import tempfile
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "ui"))
import server as ui_server  # noqa: E402
from helm_ui import core  # noqa: E402

BASELINE = REPO / "tests" / "baseline"


class Running:
    """A UI server for a test: example config, output_dir = a temp copy of tests/baseline/*.md
    (or `reports`, a list of paths, or nothing). Use as a context manager; .client is logged in."""

    def __init__(self, reports=None, config_text=None):
        self.tmp = Path(tempfile.mkdtemp(prefix="helm-ui-test-"))
        if config_text is None:
            cfg = ui_server.smoke_config(self.tmp)
            out = self.tmp / "out"
            if reports is not None:
                for f in out.glob("*.md"):
                    f.unlink()
                for r in reports:
                    shutil.copy2(r, out / Path(r).name)
        else:
            cfg = self.tmp / "config.toml"
            cfg.write_text(config_text, encoding="utf-8")
        self.config = cfg
        self.out = self.tmp / "out"

    def __enter__(self):
        self.ctx = core.Context(str(self.config))
        self.server = ui_server.make_server(self.ctx)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.client = ui_server.Client(self.server)
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)
