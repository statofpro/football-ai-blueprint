"""code/approve.py: the human gate. Nothing is placed by code.

For each flagged pick: shows the numbers, works out a capped stake, and waits for you to
type y. Approved picks are logged with the price you took. You place the bet yourself.
"""
import json
import time

from common import DATA, db, load_config, log_run


def stake_for(p: float, odds: float, cfg: dict) -> float:
    """Quarter Kelly, never above the flat stake or the bankroll cap."""
    kelly = max(0.0, (p * odds - 1) / (odds - 1)) / 4
    cap = cfg["bankroll"] * cfg["max_stake_pct"] / 100
    return round(min(cfg["flat_stake"], cap, cfg["bankroll"] * kelly), 2)


def main() -> None:
    cfg = load_config()
    path = DATA / "explained.json" if (DATA / "explained.json").exists() else DATA / "flagged.json"
    picks = json.loads(path.read_text())
    approved = 0
    for p in picks:
        stake = stake_for(p["model_p"], p["odds"], cfg)
        print(f"\n{p['match']} | {p['side']} {p['line']} {p['market']} @ {p['odds']} | model {p['model_p']:.1%} | EV {p['ev']:+.1%}")
        if p.get("summary"):
            print("Claude:", p["summary"])
        answer = input(f"Stake {stake}. Type y to log this bet, anything else to skip: ").strip().lower()
        if answer != "y":
            continue
        with db() as con:
            con.execute("INSERT INTO bets (placed_at, match_id, match, market, side, line, model_p, odds_taken, stake) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (time.time(), p["match_id"], p["match"], p["market"], p["side"], p["line"], p["model_p"], p["odds"], stake))
        approved += 1
    log_run("approve", True, f"{approved} of {len(picks)} approved")
    print(f"\n{approved} of {len(picks)} approved and logged. Place them yourself with your licensed bookmaker.")


if __name__ == "__main__":
    main()
