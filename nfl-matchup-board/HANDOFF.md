# NFL matchup board: handoff notes

Built December 21, 2026 (Week 16). Read this first, then the files.

## What it is
A web page for sports betting research. Tabs: Games, Best spots, Defense ranks, Line check. A switch changes between full season and last 5 games.

- `site/index.html`: the page. It loads `data.json` from the same folder.
- `site/data.json`: the stats, one record per line.
- `scripts/build.sh`: downloads fresh stats, then runs `calc.py` (ranks and the test) and `export.py` (writes `data.json`).

## How the ranks work
- Data: nflverse (free, on GitHub). Odds and projected quarterbacks come from its schedule file.
- WR1, WR2 and other WRs are set each week by season targets per game among receivers who played.
- Every rank is adjusted for opponents, for offense and defense, by position. A ridge fit estimates each team's strength, then each game is compared with what that opponent usually allows or gains. The owner asked for this; keep it.
- Defense #1 allows the least. Offense #1 produces the most.
- The board week is the first week with fewer than half its games finished.

## What the test found (Weeks 7 to 15)
How often starters beat their own median: 46% against defenses ranked 1-8, 49% against 9-24, 52% against 25-32. Top-10 offense against a defense ranked 23-32: 47%. Top-10 offense against a top-10 defense: 40%. The median is not a sportsbook line. Break-even at -110 is 52.4%.

## Known limits
- No live prop lines, weather or current-week injury reports.
- Fixed text in `index.html` to update when refreshing: "Weeks 7 to 15" and "tonight's Week ... finale" (wrong if no earlier-week game is left).
- Season 2026 is written into `calc.py` and `build.sh`. Regular season only.
- Whether nflverse data may be used commercially has not been checked.

## What the owner wants next
1. A free website friends can open, on GitHub Pages under a personal account. No custom domain.
2. Automatic updates: stats on Tuesday mornings, injury reports Wednesday to Saturday evenings, and a Sunday morning check. Adjust for holiday weeks.
3. Injury statuses on the board. Leave ruled-out players out of Best spots and move the next player up.
4. Clearer wording: "Packers offense #6" in the WR1 detail should say it is WR1 production only.
