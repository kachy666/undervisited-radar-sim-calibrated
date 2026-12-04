#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Simulation-calibrated projection. The hidden snapshots are simulated:
real breakouts sustain roughly 12%/day growth while one-day spikes fade
within days. For each eligible game (under 25k visits) we fit a robust
(Theil-Sen) growth curve to its log daily visits, project 30 days
forward under capped, decaying growth, and rank by the projected total
against the 100k line. The list length adapts to the week's platform
drift, and dead weeks abstain with an empty list.

Reads one snapshot JSON from <input>/<id>.in, writes {"ranked": [...]}
to <output>/<id>.out. Standard library only, deterministic, no network.
"""

import json
import math
import os
import statistics
import sys

VISIT_CAP = 25000          # only games below this many visits are eligible
BREAKOUT_LINE = 100000     # the 30-day line a breakout has to cross
SCORE_FLOOR = 130000       # projected score a pick must reach
MAX_GROWTH = 0.20          # cap on the fitted daily growth rate
PROJECTION_DAYS = 30
DEAD_WEEK_DRIFT = 1.08     # below this platform drift, abstain

DEFAULT_INPUT_DIR = "/input"
DEFAULT_OUTPUT_DIR = "/output"


def median(values):
    """Median of a non-empty sequence of numbers."""
    return statistics.median(values)


def theil_sen_slope(points):
    """Median pairwise slope of log visits vs day index.

    points: list of (x, y) with x the day index and y the log visits.
    """
    slopes = []
    for i in range(len(points)):
        xi, yi = points[i]
        for j in range(i + 1, len(points)):
            xj, yj = points[j]
            slopes.append((yj - yi) / (xj - xi))
    return median(slopes)


def clip(value, low, high):
    return low if value < low else high if value > high else value


def score_game(game):
    """Projected 30-day score for one eligible game."""
    visits = float(game.get("visits") or 0)
    favorites = float(game.get("favorites") or 0)
    sess = float(game.get("avg_session_min") or 0)
    days = int(game.get("days_since_release") or 0)
    daily = [float(v) for v in (game.get("daily_visits") or [])]

    favr = favorites / max(1.0, visits)

    # Current level: median of the last three daily counts, at least 1.
    level = max(1.0, median(daily[-3:])) if daily else 1.0

    # History since release (leading zeros are pre-release days).
    keep = min(days, len(daily)) if days > 0 else len(daily)
    hist = daily[-keep:] if keep > 0 else []
    nonzero = [(i, v) for i, v in enumerate(hist) if v > 0]

    if len(nonzero) >= 4:
        # Established game: robust log-linear growth fit.
        pts = [(x, math.log(v)) for x, v in nonzero]
        slope = theil_sen_slope(pts)
        intercept = median([y - slope * x for x, y in pts])
        mad = median([abs(y - (intercept + slope * x)) for x, y in pts])
        if mad <= 0.35:
            shrink = 1.0
        elif mad <= 0.7:
            shrink = 0.5
        else:
            shrink = 0.2
        g = clip(slope * 0.8 * shrink, 0.0, MAX_GROWTH)
        if g < 0.005:
            future = level * PROJECTION_DAYS
        else:
            future = level * ((1.0 + g) ** PROJECTION_DAYS - 1.0) / g
        projection = visits + future
        quality = 1.0 + 0.5 * min(1.0, favr / 0.08) + 0.3 * min(1.0, sess / 18.0)
        return projection * quality

    # New launch (three or fewer nonzero days): no curve to fit, so scale
    # the current level by how much players favorite it and stick around.
    return visits + level * PROJECTION_DAYS * (0.4 + 6.0 * favr) * (0.5 + sess / 15.0)


def platform_drift(games):
    """Ratio of the platform's last-day visits to its first-day visits."""
    first_total = 0.0
    last_total = 0.0
    for game in games:
        daily = game.get("daily_visits") or []
        if not daily:
            continue
        first_total += float(daily[0])
        last_total += float(daily[-1])
    if first_total <= 0:
        return float("inf") if last_total > 0 else 1.0
    return last_total / first_total


def rank_snapshot(snapshot):
    """Return the ranked list of game ids for one snapshot."""
    games = snapshot.get("games") or []
    drift = platform_drift(games)
    if drift < DEAD_WEEK_DRIFT:
        return []

    scored = []
    for game in games:
        try:
            visits = float(game.get("visits") or 0)
            if visits >= VISIT_CAP:
                continue
            gid = game.get("id")
            if not isinstance(gid, str) or not gid:
                continue
            score = score_game(game)
            # A malformed record (NaN/inf in the numbers, or an overflow
            # in the projection) must never reach the ranking: NaN breaks
            # sort order, so drop any non-finite score outright.
            if not math.isfinite(score):
                continue
            scored.append((score, gid))
        except Exception:
            continue

    scored.sort(key=lambda item: (-item[0], item[1]))
    if drift >= 1.7:
        cap = 10
    elif drift >= 1.3:
        cap = 7
    else:
        cap = 4
    return [gid for score, gid in scored if score >= SCORE_FLOOR][:cap]


def process_case(input_path, output_path):
    """Read one snapshot, write its answer; never raise."""
    try:
        with open(input_path, "r", encoding="utf-8") as handle:
            snapshot = json.load(handle)
        ranked = rank_snapshot(snapshot)
    except Exception:
        ranked = []
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)
        handle.write("\n")


def discover_inputs(input_dir, argv):
    """Resolve (case_id, input_path) pairs from argv or a directory scan."""
    if argv:
        arg = argv[0]
        if arg.endswith(".in"):
            path = arg
            case_id = os.path.splitext(os.path.basename(path))[0]
            return [(case_id, path)]
        return [(arg, os.path.join(input_dir, arg + ".in"))]
    found = []
    if os.path.isdir(input_dir):
        for name in sorted(os.listdir(input_dir)):
            if name.endswith(".in"):
                found.append((name[:-3], os.path.join(input_dir, name)))
    return found


def main(argv):
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or DEFAULT_INPUT_DIR
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR
    cases = discover_inputs(input_dir, argv)
    for case_id, input_path in cases:
        try:
            process_case(input_path, os.path.join(output_dir, case_id + ".out"))
        except Exception:
            # Last-resort: still leave a valid empty answer behind.
            try:
                os.makedirs(output_dir, exist_ok=True)
                with open(os.path.join(output_dir, case_id + ".out"), "w",
                          encoding="utf-8") as handle:
                    json.dump({"ranked": []}, handle)
                    handle.write("\n")
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
