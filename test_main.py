"""Tests for the late-excuse one-liner entry. Stdlib only.

Run with either:
    python3 -m pytest test_main.py
    python3 test_main.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from main import CANDIDATES, MAX_CHARS, ranked_candidates, score_line, select_winner

EXPECTED = (
    "Sorry I'm late — I waved at a coworker through the bus window, "
    "then realized I was supposed to be on that bus."
)
HERE = Path(__file__).resolve().parent


def _run_to_temp() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "nested" / "entry.txt"
        result = subprocess.run(
            [sys.executable, str(HERE / "main.py"), str(out)],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stderr
        return out.read_text(encoding="utf-8")


def test_output_is_exactly_one_line_within_gate():
    text = _run_to_temp()
    lines = text.splitlines()
    assert len(lines) == 1
    assert 1 <= len(lines[0]) <= MAX_CHARS
    assert len(lines[0].encode("utf-8")) >= len(lines[0])  # valid UTF-8


def test_winner_is_expected_line():
    assert select_winner() == EXPECTED
    assert _run_to_temp().strip() == EXPECTED


def test_deterministic_across_runs():
    assert _run_to_temp() == _run_to_temp()
    assert select_winner() == select_winner()


def test_pool_is_original_sized_and_eligible():
    assert len(CANDIDATES) >= 18
    assert len(set(CANDIDATES)) == len(CANDIDATES)
    for line in CANDIDATES:
        assert 1 <= len(line) <= MAX_CHARS
        assert "\n" not in line


def test_scoring_penalizes_cliche():
    cliche = "Sorry I'm late — traffic was bad and my alarm did not go off again today."
    assert score_line(cliche) < score_line(EXPECTED)


def test_scoring_penalizes_overlong():
    overlong = EXPECTED + " " + "and then some more explaining happened here" * 3
    assert len(overlong) > MAX_CHARS
    assert score_line(overlong) < score_line(EXPECTED)


def test_winner_wins_by_a_real_margin():
    ranked = ranked_candidates()
    assert ranked[0][1] == EXPECTED
    assert ranked[0][0] > ranked[1][0]  # craft margin, not a tie-break
    assert [s for s, _ in ranked] == sorted((s for s, _ in ranked), reverse=True)


def test_env_override_for_local_testing():
    import os

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "env-entry.txt"
        env = {**os.environ, "ENTRY_OUTPUT": str(out)}
        result = subprocess.run(
            [sys.executable, str(HERE / "main.py")],
            capture_output=True, text=True, timeout=30, env=env,
        )
        assert result.returncode == 0, result.stderr
        assert out.read_text(encoding="utf-8").strip() == EXPECTED


def test_scoring_penalizes_boss_unsafe():
    unsafe = "Sorry I'm late — I was hungover and honestly didn't feel like coming in."
    assert score_line(unsafe) < score_line(EXPECTED)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
    print(f"{len(tests)} tests passed")
