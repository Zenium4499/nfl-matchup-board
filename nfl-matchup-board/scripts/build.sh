#!/bin/bash
# Downloads the latest stats and rebuilds site/data.json. Needs: pip install pandas numpy pyarrow
set -e
cd "$(dirname "$0")/.."; mkdir -p data
B=https://github.com/nflverse/nflverse-data/releases/download
for u in stats_player/stats_player_week_2026.csv stats_team/stats_team_week_2026.csv pbp/play_by_play_2026.parquet schedules/games.csv injuries/injuries_2026.csv snap_counts/snap_counts_2026.csv rosters/roster_2026.csv; do
  curl -fsSL -o "data/$(basename $u)" "$B/$u"; done
python3 scripts/calc.py && python3 scripts/export.py && python3 scripts/lines.py
