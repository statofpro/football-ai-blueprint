"""code/prices.py: compare our chance with the market and flag real edges.

Bookmaker odds come from a CSV you fill in by hand (match_id,market,side,line,odds).
Polymarket prices can be read from its public, read only market data API. Nothing here
places a bet or a trade.

  python prices.py --odds data/sample_odds.csv
  python prices.py --polymarket-search "Premier League"
"""
import argparse
import csv
import json
import urllib.error
import urllib.parse
import urllib.request

from common import DATA, load_config, log_run

GAMMA = "https://gamma-api.polymarket.com"


def ev(p: float, odds: float) -> float:
    """Expected value per 1 staked: model probability x decimal odds - 1."""
    return p * odds - 1


def flag_edges(probs: list, odds_rows: list, min_edge: float) -> list:
    by = {(r["match_id"], r["market"]): r for r in probs}
    flagged = []
    for o in odds_rows:
        r = by.get((o["match_id"], o["market"]))
        line = f"{float(o['line']):.1f}"
        if not r or line not in r["p_over"]:
            continue
        p = r["p_over"][line] if o["side"] == "over" else 1 - r["p_over"][line]
        value = ev(p, float(o["odds"]))
        row = {"match_id": o["match_id"], "match": f"{r['home']} v {r['away']}", "market": o["market"],
               "side": o["side"], "line": float(o["line"]), "model_p": round(p, 4), "odds": float(o["odds"]),
               "implied_p": round(1 / float(o["odds"]), 4), "ev": round(value, 4), "expected": r["expected"]}
        print(f"{'FLAG ' if value >= min_edge else '     '}{row['match']} | {o['side']} {line} {o['market']} @ {o['odds']}"
              f" | model {p:.1%} vs price {1 / float(o['odds']):.1%} | EV {value:+.1%}")
        if value >= min_edge:
            flagged.append(row)
    return flagged


def polymarket_search(query: str, limit: int = 5) -> list:
    """Read only: open markets whose question contains the query, with their prices."""
    url = f"{GAMMA}/markets?" + urllib.parse.urlencode({"closed": "false", "limit": 200, "order": "volume24hr", "ascending": "false"})
    req = urllib.request.Request(url, headers={"User-Agent": "statof-blueprint/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            markets = json.load(r)
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            raise SystemExit("Python cannot check web certificates. On a Mac with python.org Python, run "
                             "'Install Certificates.command' from your Python folder in Applications, then retry.")
        raise SystemExit(f"Polymarket did not answer: {e.reason}. Check your connection, or whether Polymarket is available where you live.")
    hits = [m for m in markets if query.lower() in (m.get("question") or "").lower()][:limit]
    for m in hits:
        names, prices = json.loads(m.get("outcomes") or "[]"), json.loads(m.get("outcomePrices") or "[]")
        print(m["question"], "|", ", ".join(f"{n} {float(p):.2f}" for n, p in zip(names, prices)))
    return hits


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--odds")
    a.add_argument("--polymarket-search")
    args = a.parse_args()
    if args.polymarket_search:
        polymarket_search(args.polymarket_search)
        return
    if not args.odds:
        a.error("choose --odds or --polymarket-search")
    cfg = load_config()
    probs = json.loads((DATA / "probabilities.json").read_text())
    with open(args.odds, encoding="utf-8") as f:
        flagged = flag_edges(probs, list(csv.DictReader(f)), cfg["min_edge"])
    (DATA / "flagged.json").write_text(json.dumps(flagged, indent=2))
    log_run("prices", True, f"{len(flagged)} flagged")
    print(f"{len(flagged)} flagged with EV of {cfg['min_edge']:.0%} or more")


if __name__ == "__main__":
    main()
