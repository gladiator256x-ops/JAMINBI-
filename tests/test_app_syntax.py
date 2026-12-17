"""Basic repository smoke test for the Streamlit dashboard source."""
from pathlib import Path


def test_dashboard_source_compiles():
    source = Path(__file__).resolve().parents[1] / "app.py"
    assert source.is_file(), "app.py must exist"
    compile(source.read_text(encoding="utf-8"), str(source), "exec")
