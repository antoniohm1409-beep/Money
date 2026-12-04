# Radar de valor — datos

Separate from the outreach pipeline. `fetch.py` builds the data file for the private
"Radar de valor" artifact (LaLiga and Premier League betting-value tool).

- Source: FotMob's public league stats page and the full lists it links to.
- Output: one JSON file with each league's table (played, goals for, goals against) and
  every listed player's minutes, matches, position group and season totals of shots,
  shots on target, successful dribbles, tackles, interceptions and fouls (from the
  per-90 values FotMob publishes, rounded to one decimal there).
- The script stops without writing if a table's goals do not balance or a league
  comes back short.

```bash
python3 valor/fetch.py /tmp/data.json
```

The artifact reads `data.json` beside its page; publishing only that file updates it.
