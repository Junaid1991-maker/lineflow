"""LineFlow calculations: standard industrial engineering line balancing.

No Streamlit code in this file, so every formula can be read and tested alone.
A line is a pandas table with three columns:
    operation   name of the operation
    cycle_sec   standard cycle time, seconds per piece
    operators   number of operators assigned
"""
import math

import pandas as pd

COLUMNS = ["operation", "cycle_sec", "operators"]
TINY = 1e-9  # absorbs rounding noise when two times are compared


def sample_line():
    """Simulated 5-pocket jeans line: 18 operations, 34 operators."""
    rows = [
        ("Make belt loops", 18, 1),
        ("Prepare back pockets", 60, 3),
        ("Prepare coin pocket and fly", 33, 1),
        ("Attach coin pocket and facings", 50, 2),
        ("Attach pocket bags", 26, 1),
        ("Topstitch front pockets", 26, 1),
        ("Close pocket bags", 50, 2),
        ("Attach zip and fly", 90, 4),
        ("Join yokes and back rise", 50, 2),
        ("Attach back pockets", 69, 2),
        ("Join side seams", 40, 1),
        ("Topstitch side seams", 27, 1),
        ("Join inseam", 42, 3),
        ("Attach waistband and labels", 63, 2),
        ("Close waistband ends", 33, 1),
        ("Hem leg bottoms", 36, 2),
        ("Bartacks, buttonhole and patch", 100, 4),
        ("Attach button and rivets", 30, 1),
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


def clean_line(table):
    """Drop blank rows and return (line, problems found in the rest)."""
    line = table[COLUMNS].copy()
    line["operation"] = line["operation"].fillna("").astype(str).str.strip()
    line["cycle_sec"] = pd.to_numeric(line["cycle_sec"], errors="coerce")
    line["operators"] = pd.to_numeric(line["operators"], errors="coerce")
    blank = (line["operation"] == "") & line["cycle_sec"].isna() & line["operators"].isna()
    line = line[~blank].reset_index(drop=True)

    problems = []
    for i, row in line.iterrows():
        name = row["operation"] or f"Row {i + 1}"
        if row["operation"] == "":
            problems.append(f"{name}: add an operation name.")
        if not row["cycle_sec"] > 0:
            problems.append(f"{name}: cycle time must be above 0 seconds.")
        if not (row["operators"] >= 1 and row["operators"] % 1 == 0):
            problems.append(f"{name}: operators must be a whole number, 1 or more.")
    return line, problems


def analyse(line, shift_min, target=None):
    """Return every headline number for one line."""
    times = line["cycle_sec"] / line["operators"]  # effective cycle time
    bottleneck_sec = times.max()                   # the slowest one sets the pace
    work_sec = line["cycle_sec"].sum()
    operators = int(line["operators"].sum())
    shift_sec = shift_min * 60
    efficiency = work_sec / (operators * bottleneck_sec) * 100

    result = {
        "times": times,
        "bottlenecks": [i for i, t in times.items() if t >= bottleneck_sec - TINY],
        "bottleneck_sec": bottleneck_sec,
        "work_sec": work_sec,
        "operators": operators,
        "output": math.floor(shift_sec / bottleneck_sec + TINY),
        "efficiency": efficiency,
        "balance_delay": 100 - efficiency,
        "takt_sec": None,
        "min_operators": None,
    }
    if target:
        result["takt_sec"] = shift_sec / target
        result["min_operators"] = math.ceil(work_sec / result["takt_sec"] - TINY)
    return result


def suggest(line, shift_min, target=None):
    """Rule-based suggestion. The engineer decides; nothing changes by itself.

    1. Give 1 operator to the bottleneck (to each one, if several are tied).
    2. Take that operator from the operation that stays fastest without them.
       It must have 2 or more operators and stay below today's bottleneck.
    3. If nobody can be spared, work out what 1 extra operator would do.
    """
    now = analyse(line, shift_min, target)
    changed = line.copy()
    moves = []
    for to in now["bottlenecks"]:
        best = None
        for i, row in changed.iterrows():
            if i in now["bottlenecks"] or row["operators"] < 2:
                continue
            time_after = row["cycle_sec"] / (row["operators"] - 1)
            if time_after < now["bottleneck_sec"] - TINY and (best is None or time_after < best[1]):
                best = (i, time_after)
        if best is None:
            moves = []
            break
        changed.loc[best[0], "operators"] -= 1
        changed.loc[to, "operators"] += 1
        moves.append((best[0], to))

    if moves:
        kind = "move"
    else:
        kind = "add"
        changed = line.copy()
        for to in now["bottlenecks"]:
            changed.loc[to, "operators"] += 1
    return {"kind": kind, "moves": moves, "line": changed,
            "now": now, "after": analyse(changed, shift_min, target)}


def suggestion_text(line, s):
    """Turn a suggestion into plain sentences."""
    now, after = s["now"], s["after"]
    names = line["operation"]
    slow = " and ".join(f"'{names[i]}'" for i in now["bottlenecks"])
    verb = "are tied as the bottleneck" if len(now["bottlenecks"]) > 1 else "is the bottleneck"
    text = f"{slow} {verb} at {now['bottleneck_sec']:.1f} s. "
    if s["kind"] == "move":
        parts = [f"1 operator from '{names[a]}' (under-loaded at {now['times'][a]:.1f} s) to '{names[b]}'"
                 for a, b in s["moves"]]
        text += "Consider moving " + ", and ".join(parts) + ". "
        text += (f"With the same {now['operators']} operators, efficiency would go from "
                 f"{now['efficiency']:.1f}% to {after['efficiency']:.1f}% and output from "
                 f"{now['output']:,} to {after['output']:,} pieces a day.")
    else:
        n = len(now["bottlenecks"])
        text += (f"No other operation can spare an operator without becoming as slow. Adding {n} operator"
                 f"{'s' if n > 1 else ''} there would take output from {now['output']:,} to {after['output']:,} "
                 f"pieces a day, with efficiency going from {now['efficiency']:.1f}% to {after['efficiency']:.1f}%.")
    return text
