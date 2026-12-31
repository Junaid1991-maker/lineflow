"""Expected values here were worked out by hand (see README), not copied from the code."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from balancing import COLUMNS, analyse, clean_line, sample_line, suggest, suggestion_text


def make(*rows):
    return pd.DataFrame(rows, columns=COLUMNS)


def test_sample_before():
    line = sample_line()
    r = analyse(line, 480, 800)
    assert len(line) == 18 and r["operators"] == 34 and r["work_sec"] == 843
    assert line["operation"][r["bottlenecks"][0]] == "Join side seams"
    assert r["bottleneck_sec"] == 40 and r["output"] == 720
    assert r["efficiency"] == pytest.approx(61.985, abs=0.001)
    assert r["balance_delay"] == pytest.approx(38.015, abs=0.001)
    assert r["takt_sec"] == 36 and r["min_operators"] == 24


def test_sample_after_one_move():
    line = sample_line()
    s = suggest(line, 480, 800)
    (a, b), = s["moves"]
    assert (line["operation"][a], line["operation"][b]) == ("Join inseam", "Join side seams")
    assert s["after"]["operators"] == 34
    assert s["after"]["bottleneck_sec"] == 34.5 and s["after"]["output"] == 834
    assert s["after"]["efficiency"] == pytest.approx(71.867, abs=0.001)
    assert "62.0% to 71.9%" in suggestion_text(line, s)


def test_context_example():
    assert analyse(make(("Attach pocket", 42, 2)), 480)["bottleneck_sec"] == 21


def test_no_target():
    r = analyse(sample_line(), 480, 0)
    assert r["takt_sec"] is None and r["min_operators"] is None


def test_nobody_to_spare():
    s = suggest(make(("A", 30, 1), ("B", 20, 1)), 480)
    assert s["kind"] == "add" and s["after"]["bottleneck_sec"] == 20


def test_tied_bottlenecks_both_get_help():
    s = suggest(make(("A", 40, 1), ("B", 40, 1), ("C", 40, 4)), 480)
    assert s["moves"] == [(2, 0), (2, 1)] and s["after"]["bottleneck_sec"] == 20


@pytest.mark.parametrize("row", [("", 10, 1), ("A", 0, 1), ("A", None, 1), ("A", 10, 0), ("A", 10, 1.5), ("A", 10, None)])
def test_bad_rows_are_reported(row):
    assert len(clean_line(make(row, ("Good", 10, 1)))[1]) == 1


def test_blank_rows_are_ignored():
    line, problems = clean_line(make((None, None, None), ("A", 10, 1)))
    assert len(line) == 1 and problems == []


def test_a_suggested_move_never_makes_the_line_slower():
    line = sample_line()
    while (s := suggest(line, 480))["kind"] == "move":
        assert s["after"]["bottleneck_sec"] < s["now"]["bottleneck_sec"]
        line = s["line"]
