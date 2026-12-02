"""code/model.py: turn team averages into a chance for each line.

Negative binomial for corners and cards: like a Poisson, but it allows the wide spread
real matches have. Small samples are pulled towards the league average (shrinkage).
The maths sets the number. Claude only explains it later.
"""
import json
import math

from common import DATA, load_config, log_run


def shrink(team_avg: float, league_half: float, games: int, k: int) -> float:
    """Few games? Trust the league more. Many games? Trust the team more."""
    w = games / (games + k)
    return w * team_avg + (1 - w) * league_half


def expected_total(r: dict, k: int) -> float:
    half = r["league_avg"] / 2  # one team's share of a league match
    home = (shrink(r["home_for"], half, r["games_home"], k) + shrink(r["away_against"], half, r["games_away"], k)) / 2
    away = (shrink(r["away_for"], half, r["games_away"], k) + shrink(r["home_against"], half, r["games_home"], k)) / 2
    return home + away


def nb_pmf(y: int, mu: float, size: float) -> float:
    """Negative binomial with mean mu; variance = mu + mu^2 / size."""
    return math.exp(math.lgamma(y + size) - math.lgamma(size) - math.lgamma(y + 1)
                    + size * math.log(size / (size + mu)) + y * math.log(mu / (size + mu)))


def p_over(line: float, mu: float, size: float) -> float:
    return 1 - sum(nb_pmf(y, mu, size) for y in range(int(math.floor(line)) + 1))


def main() -> None:
    cfg = load_config()
    rows = json.loads((DATA / "stats.json").read_text())
    out = []
    for r in rows:
        mu = expected_total(r, cfg["shrink_games"])
        size = cfg["dispersion"][r["market"]]
        lines = {f"{x + 0.5:.1f}": round(p_over(x + 0.5, mu, size), 4) for x in range(int(mu) - 3, int(mu) + 3) if x >= 0}
        out.append({**r, "expected": round(mu, 2), "p_over": lines})
        print(f"{r['home']} v {r['away']} | {r['market']}: expected {mu:.2f} | "
              + ", ".join(f"over {k} {v:.0%}" for k, v in lines.items()))
    (DATA / "probabilities.json").write_text(json.dumps(out, indent=2))
    log_run("model", True, f"{len(out)} rows")


if __name__ == "__main__":
    main()
