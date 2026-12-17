"""Reproducibility tests for Part B.

The pipeline runs in a temporary copy of the folder, so tracked outputs are never touched.
Values are compared with tolerances: the committed outputs came from Colab, and numerical
libraries on other platforms differ in the last digits.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest

PART_B = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def run():
    work = Path(tempfile.mkdtemp(prefix="part_b_run_"))
    shutil.copy(PART_B / "run_part_b.py", work / "run_part_b.py")
    if (PART_B / "data").exists():
        shutil.copytree(PART_B / "data", work / "data")
    result = subprocess.run(
        [sys.executable, "run_part_b.py"],
        cwd=work, capture_output=True, text=True, timeout=900,
    )
    yield work, result
    shutil.rmtree(work, ignore_errors=True)


def test_pipeline_runs_cleanly(run):
    _, result = run
    assert result.returncode == 0, result.stderr[-2000:]


def test_reference_check_passes(run):
    _, result = run
    assert "37 of 37" in result.stdout, result.stdout[-2000:]


def test_model_performance(run):
    work, _ = run
    perf = pd.read_csv(work / "outputs" / "model_performance_summary.csv").set_index("model")
    assert perf.loc["Baseline OLS", "in_sample_R2"] == pytest.approx(0.6291, abs=1e-3)
    held_out = {
        "Baseline OLS": -0.2936,
        "Spatial Error (pseudo R2)": -1.0242,
        "XGBoost": -0.7255,
        "Geographically Weighted Regression": -0.9159,
    }
    for model, expected in held_out.items():
        assert perf.loc[model, "mean_held_out_R2"] == pytest.approx(expected, abs=1e-3)


def test_no_model_beats_regional_baseline(run):
    work, _ = run
    perf = pd.read_csv(work / "outputs" / "model_performance_summary.csv")
    assert (perf["mean_held_out_R2"] < 0).all()


def test_hexagon_table_shape(run):
    work, _ = run
    df = pd.read_csv(work / "outputs" / "hexagon_results.csv")
    assert df.shape == (617, 15)