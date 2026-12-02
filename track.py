"""code/track.py: log results and closing prices, then print the scorecard.

  python track.py close <bet_id> <closing_odds> <won|lost|void>
  python track.py report

Closing line value (CLV): did you get a better price than the market's last price?
Beating the close, over hundreds of bets, is the most honest sign of a real edge.
"""
import sys

from common import db


def close(bet_id: int, closing: float, result: str) -> None:
    if result not in ("won", "lost", "void"):
        raise SystemExit("result must be won, lost or void")
    with db() as con:
        n = con.execute("UPDATE bets SET closing_odds = ?, result = ? WHERE id = ?", (closing, result, bet_id)).rowcount
    print("updated" if n else f"no bet with id {bet_id}")


def report() -> None:
    with db() as con:
        rows = con.execute("SELECT stake, odds_taken, closing_odds, result FROM bets ORDER BY placed_at").fetchall()
        runs = con.execute("SELECT count(*), sum(ok) FROM runs").fetchone()
    settled = [r for r in rows if r[3] in ("won", "lost")]
    staked = sum(r[0] for r in settled)
    profit = sum(r[0] * (r[1] - 1) if r[3] == "won" else -r[0] for r in settled)
    clv = [r[1] / r[2] - 1 for r in rows if r[2]]
    bank, peak, worst = 0.0, 0.0, 0.0
    for r in settled:
        bank += r[0] * (r[1] - 1) if r[3] == "won" else -r[0]
        peak = max(peak, bank)
        worst = min(worst, bank - peak)
    print("SCORECARD")
    print(f"  Sample size      {len(settled)} settled of {len(rows)} logged (aim for 500 or more)")
    print(f"  ROI              {profit / staked:+.1%}" if staked else "  ROI              no settled bets yet")
    print(f"  Average CLV      {sum(clv) / len(clv):+.1%} over {len(clv)} bets" if clv else "  Average CLV      no closing prices yet")
    print(f"  Max drawdown     {worst:.2f}")
    print(f"  Runs logged      {runs[0]} ({runs[1] or 0} ok)")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "close" and len(sys.argv) == 5:
        close(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
    elif len(sys.argv) == 2 and sys.argv[1] == "report":
        report()
    else:
        print(__doc__)
