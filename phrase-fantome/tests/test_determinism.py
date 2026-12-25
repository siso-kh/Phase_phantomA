"""Determinism: two CLI runs produce identical JSON bytes."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def test_cli_deterministic(tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["P6_FIXED_NOW"] = "2026-12-22T00:00:00Z"
    out1 = tmp_path / "a.json"
    out2 = tmp_path / "b.json"
    cmd = [PYTHON, "-m", "extract", "classify", "--file", str(ROOT / "data/snapshots/01.html")]
    r1 = subprocess.run(cmd + ["--out", str(tmp_path / "out1")], capture_output=True, text=True, env=env)
    r2 = subprocess.run(cmd + ["--out", str(tmp_path / "out2")], capture_output=True, text=True, env=env)
    assert r1.returncode == 0, r1.stderr
    assert r2.returncode == 0, r2.stderr
    assert r1.stdout.encode() == r2.stdout.encode()
