"""Shared helpers for tests/features/ (not a test file itself).

Test configs are built from helm.config.example.toml with some source lines set or
added, and written to a temporary folder, so they keep working as keys are added.
"""

import atexit
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures"
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def load_script(name):
    """Import scripts/<name>.py as a module (the names have hyphens)."""
    path = REPO / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def config_text(sources=None, output_dir=None):
    """The example config with each `key = entry` in `sources` set (replaced, or added if new)."""
    text = EXAMPLE
    for key, entry in (sources or {}).items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        line = f'"{key}" = {entry}'
        text, n = pat.subn(lambda _m: line, text)
        if n == 0:
            text = text.rstrip("\n") + "\n" + line + "\n"
    if output_dir is not None:
        text = text.replace('output_dir = ".untracked/"', f"output_dir = '{output_dir}'")
    return text


def write_config(folder, sources=None, output_dir=None, name="config.toml"):
    p = Path(folder) / name
    p.write_text(config_text(sources, output_dir), encoding="utf-8")
    return p


_CLEAN = {}


def clean_config():
    """The example config with output_dir set to an empty temporary folder (made once per run,
    removed at exit). A script that looks in output_dir for an earlier run's file (the world-model
    snapshot, a flow baseline) then sees nothing, whatever earlier skill runs left in the repo's
    .untracked/ (HB-209). Use it wherever a test asserts what happens with no such file."""
    if "path" not in _CLEAN:
        folder = Path(tempfile.mkdtemp(prefix="helm-clean-"))
        atexit.register(shutil.rmtree, folder, ignore_errors=True)
        (folder / "out").mkdir()
        _CLEAN["path"] = write_config(folder, output_dir=(folder / "out").as_posix())
    return _CLEAN["path"]


def toml_path(path):
    """A path as a TOML literal string."""
    return "'" + Path(path).as_posix() + "'"


def run_script(name, *args, env=None, cwd=REPO):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{name}.py"), *map(str, args)],
                       cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=env or ENV)
    return r.returncode, r.stdout, r.stderr
