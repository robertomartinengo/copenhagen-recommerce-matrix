import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def test_model_validation_script_runs_offline():
    """The validation script must run offline, exit 0, and emit all sections."""
    result = subprocess.run(
        [sys.executable, "scripts/model_validation.py"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "# CPI Model Validation Report (TODO 3.08)" in out
    assert "## 1. Baseline Top-5 per business profile" in out
    assert "## 2. Sensitivity analysis (Top-3 stability" in out
    assert "## 3. Rank stability across profiles (Spearman correlation)" in out
    assert "## 4. Reality check: high CPI vs existing second-hand shops" in out
    assert "## 5. Conclusions and limits" in out
    assert "Top-3 changed" in out