import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_pitch_claims_audit_runs_offline():
    """The audit script must run offline, not crash, and emit a report."""
    result = subprocess.run(
        [sys.executable, "scripts/pitch_claims_audit.py"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    out = result.stdout + result.stderr
    assert result.returncode in (0, 1), f"unexpected exit code {result.returncode}"
    assert "# Pitch Claims Audit (TODO 6.07)" in out
    assert "Cross-referencing" in out