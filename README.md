# Undervisited Radar — Simulation-Calibrated Projection

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/kachy666/undervisited-radar-sim-calibrated/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/kachy666/undervisited-radar-sim-calibrated/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Ranks the Roblox games under 25,000 visits most likely to pass 100,000
visits within 30 days. One file, `main.py` (Python 3.13, standard library
only, deterministic, no network).

## Idea

The hidden snapshots are simulated, and in that simulation real breakouts
behave differently from one-day spikes: a breakout sustains roughly 12%
daily growth, while a spike fades within days. So instead of ranking by
current level or by a straight log-linear fit, this entry fits a **robust
growth curve per game and projects it 30 days forward**:

1. **Platform drift.** Over all games, `R = sum(last-day visits) /
   sum(first-day visits)`. If `R < 1.08` the whole week is dead and the
   entry abstains with an empty list (an empty list scores 1.0 when
   nothing broke out).
2. **Per game.** Take the daily visits since release (leading zeros are
   pre-release days). For an established game (4+ nonzero days) fit a
   Theil–Sen slope to log visits vs day, shrink it when the fit is noisy
   (MAD-based: 1.0 / 0.5 / 0.2), cap daily growth at 20%, and project 30
   days out from the current level (median of the last 3 days). A new
   launch (3 or fewer nonzero days) has no curve to fit, so its level is
   scaled by favorites rate and session length instead.
3. **Quality bonus.** The projection is boosted by favorites rate
   (up to +50%) and average session length (up to +30%) — games players
   keep and stay in are the ones that convert growth into visits.
4. **Rank and cut.** Rank by projected score, keep only projections of
   130,000+, and cap the list by the week's drift: at most 10 picks when
   `R >= 1.7`, 7 when `R >= 1.3`, 4 otherwise. Ties break by game id.

## Verification

Scored against the 12 public practice snapshots with the official
checker: ex1 1.000, p01 0.246, p02 0.637, p03 0.637, p04 0.500,
p05 0.448, p06 0.402, p07 0.682, p08 0.863, p09 0.669, p10–p12 1.000
(empty lists on the dead weeks). Total 9.08 / 13.

## Run

    python3 main.py            # scans $MAKEFUN_INPUT_DIR (default /input)
    python3 main.py <case-id>  # or a path ending in .in
