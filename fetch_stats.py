"""code/fetch_stats.py: get team stats from Statof, or from a CSV export.

  python fetch_stats.py --csv data/sample_matches.csv      # no account needed
  python fetch_stats.py --match 457690                      # Statof MCP, live
  python fetch_stats.py --mcp-file data/sample_mcp_answer.json

The Statof MCP answers today's free match with no account. Any other match needs a
personal link key from statof.com/mcp: export STATOF_MCP_KEY=sk_live_...
Writes data/stats.json in one row format, whatever the source.
"""
import argparse
import csv
import json
import os
import urllib.request

from common import DATA, log_run

MCP_URL = os.environ.get("STATOF_MCP_URL", "https://statof.com/api/mcp")
MARKET = {"corners": "corners", "total_cards": "cards"}  # Statof stat name -> our market name
FIELDS = ["home_for", "home_against", "away_for", "away_against", "league_avg"]


def from_csv(path: str) -> list:
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k in FIELDS:
                r[k] = float(r[k])
            r["games_home"], r["games_away"] = int(r["games_home"]), int(r["games_away"])
            rows.append(r)
    return rows


def call_mcp(match_id: int) -> dict:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "get_match_context", "arguments": {"match_id": match_id, "stats": list(MARKET)}}}
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "User-Agent": "statof-blueprint/1.0"}
    if os.environ.get("STATOF_MCP_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["STATOF_MCP_KEY"]
    req = urllib.request.Request(MCP_URL, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode()
    # The server streams one event: "data: {...}"
    payload = next(line[6:] for line in text.splitlines() if line.startswith("data: "))
    answer = json.loads(payload)
    result = answer.get("result", {})
    if result.get("isError"):
        raise RuntimeError("Statof says: " + result["content"][0]["text"])
    return result["structuredContent"]


def from_mcp_answer(sc: dict) -> list:
    m, home, away = sc["match"], sc["home_team"], sc["away_team"]
    league_avg = sc.get("league_average_per_match") or {}
    combined = {s["stat"]: s["match_total"]["avg"] for s in sc.get("combined_venue_sample", {}).get("stats", [])}
    h = {s["stat"]: s for s in home["venue_form"]["stats"]}
    a = {s["stat"]: s for s in away["venue_form"]["stats"]}
    rows = []
    for stat, market in MARKET.items():
        if stat not in h or stat not in a:
            continue
        rows.append({"match_id": str(m["id"]), "date": m["kickoff_utc"][:10], "league": m["league"],
                     "home": home["name"], "away": away["name"], "market": market,
                     "home_for": h[stat]["for"]["avg"], "home_against": h[stat]["against"]["avg"],
                     "away_for": a[stat]["for"]["avg"], "away_against": a[stat]["against"]["avg"],
                     # league average when Statof has one, else the combined sample of both teams
                     "league_avg": league_avg.get(stat, combined.get(stat)),
                     "games_home": h[stat]["for"]["n"], "games_away": a[stat]["for"]["n"]})
    return rows


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv")
    p.add_argument("--match", type=int)
    p.add_argument("--mcp-file")
    args = p.parse_args()
    if args.csv:
        rows = from_csv(args.csv)
    elif args.match:
        rows = from_mcp_answer(call_mcp(args.match))
    elif args.mcp_file:
        with open(args.mcp_file, encoding="utf-8") as f:
            rows = from_mcp_answer(json.load(f)["result"]["structuredContent"])
    else:
        p.error("choose --csv, --match or --mcp-file")
    (DATA / "stats.json").write_text(json.dumps(rows, indent=2))
    log_run("fetch_stats", True, f"{len(rows)} rows")
    print(f"saved {len(rows)} rows to data/stats.json")
    for r in rows:
        print(f"  {r['home']} v {r['away']} | {r['market']}: home {r['home_for']}/{r['home_against']}, "
              f"away {r['away_for']}/{r['away_against']}, league {r['league_avg']}")


if __name__ == "__main__":
    main()
