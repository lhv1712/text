import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.database.connection import SessionLocal
from backend.database.models import (
    Army,
    Battle,
    NpcProfile,
    Population,
    WorldEvent,
)
from backend.main import app

client = TestClient(app)

ROOT = Path(__file__).resolve().parent.parent


def _reset_world():
    db = SessionLocal()
    try:
        db.query(Battle).delete()
        db.query(Army).delete()
        db.query(NpcProfile).delete()
        db.query(Population).delete()
        db.query(WorldEvent).delete()
        db.commit()
    finally:
        db.close()


@pytest.mark.slow
def test_30_day_simulation_under_bound():
    from backend.systems.simulator import simulate_day

    db = SessionLocal()
    try:
        start = time.perf_counter()
        for day in range(1, 31):
            result = simulate_day(db, day, 5)
            assert result["errors"] == []
        elapsed = time.perf_counter() - start
    finally:
        db.close()
    assert elapsed < 30, f"30-day simulation took {elapsed:.1f}s (bound 30s)"


def test_layout_targets_1920x1080():
    css = (ROOT / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
    assert "grid-template-columns" in css
    assert "100vw" in css or "100vh" in css
    assert "overflow: hidden" in css


def test_build_output_present():
    dist_index = ROOT / "frontend" / "dist" / "index.html"
    if not dist_index.exists():
        pytest.skip("frontend/dist not built")
    assert dist_index.read_text(encoding="utf-8").find("<div id=\"root\">") >= 0