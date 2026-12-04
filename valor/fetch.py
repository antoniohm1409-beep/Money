"""Radar de valor: team and player stats for LaLiga and the Premier League.

Reads FotMob's public league stats page and the full lists that page links to
("see all"), and writes one JSON file the Radar de valor artifact reads.

Usage: python3 valor/fetch.py OUTFILE
"""
import gzip
import json
import re
import sys
import time
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
LEAGUES = {"laliga": (87, "laliga"), "premier": (47, "premier-league")}
# radar field -> FotMob list. StatValue in each list is per 90 minutes.
STATS = {
    "sh": "total_scoring_att",
    "sot": "ontarget_scoring_att",
    "drb": "won_contest",
    "tkl": "total_tackle",
    "int": "interception",
    "fls": "fouls",
}
# FotMob name -> name used in the app
TEAM = {
    "Atlético Madrid": "Atlético de Madrid", "Real Betis": "Betis", "Racing Santander": "Racing",
    "Athletic Club": "Athletic", "Deportivo Alavés": "Alavés", "Deportivo A Coruña": "Deportivo",
    "Celta Vigo": "Celta", "Celta de Vigo": "Celta", "Racing de Santander": "Racing", "Valencia CF": "Valencia", "Brighton & Hove Albion": "Brighton", "Brighton and Hove Albion": "Brighton", "AFC Bournemouth": "Bournemouth",
    "Tottenham Hotspur": "Tottenham",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=40) as r:
        body = r.read()
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    return body.decode("utf-8")


def pos_group(ids):
    """FotMob position ids are pitch row*10+column: row 1 goalkeeper, rows 2-5
    defence and wing-backs, 6-7 midfield, 8 and above attack and wings.
    Majority vote over the positions played; the first listed wins ties."""
    g = ["POR" if i // 10 <= 1 else "DEF" if i // 10 <= 5 else "MED" if i // 10 <= 7 else "DEL" for i in ids or []]
    return max(g, key=lambda x: (g.count(x), -g.index(x))) if g else "?"


def league(key):
    lid, slug = LEAGUES[key]
    html = get(f"https://www.fotmob.com/leagues/{lid}/stats/{slug}")
    pp = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S).group(1))["props"]["pageProps"]
    links = {p["participant"]["stat"]["name"]: p["fetchAllUrl"] for p in pp["stats"]["players"]}
    players = {}
    for r in json.loads(get(links["mins_played"]))["TopLists"][0]["StatList"]:
        players[r["ParticiantId"]] = {
            "n": r["ParticipantName"], "t": TEAM.get(r["TeamName"], r["TeamName"]), "lg": key,
            "pos": pos_group(r.get("Positions")), "min": int(r["MinutesPlayed"]), "pj": int(r["MatchesPlayed"]),
        }
    for field, stat in STATS.items():
        time.sleep(1)
        rows = json.loads(get(links[stat]))["TopLists"][0]["StatList"]
        floor = min(r["MinutesPlayed"] for r in rows)  # the list only ranks players with this many minutes
        seen = set()
        for r in rows:
            p = players.get(r["ParticiantId"])
            if p:
                p[field] = round(r["StatValue"] * p["min"] / 90, 1)  # season total from the per-90 value
                seen.add(r["ParticiantId"])
        for pid, p in players.items():
            if pid not in seen:
                p[field] = 0 if p["min"] >= floor else None  # absent above the floor = none recorded
    teams = []
    for tbl in pp["table"]:
        for row in tbl["data"]["table"]["all"]:
            gf, gc = (int(x) for x in row["scoresStr"].split("-"))
            teams.append({"n": TEAM.get(row["name"], row["name"]), "pj": int(row["played"]), "gf": gf, "gc": gc})
    if sum(t["gf"] for t in teams) != sum(t["gc"] for t in teams):
        raise SystemExit(f"{key}: goals for and against do not balance")
    return list(players.values()), teams


def main():
    res = {"fetched": time.strftime("%Y-%m-%d %H:%M"), "src": "FotMob", "players": [], "teams": {}}
    for key in LEAGUES:
        players, teams = league(key)
        if len(players) < 200 or len(teams) != 20:
            raise SystemExit(f"{key}: unexpected size ({len(players)} players, {len(teams)} teams)")
        res["players"] += players
        res["teams"][key] = teams
        print(key, len(players), "players,", len(teams), "teams")
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
