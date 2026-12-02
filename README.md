# Statof football AI blueprint

A small Python system that reads football statistics from Statof, turns them into a probability for each corners and cards line, compares that with the price, and flags only real gaps. Claude explains each flag in plain words. You approve every bet yourself. Nothing is ever placed by code.

Companion code for the article on X by [@statofcom](https://x.com/statofcom).

## What you need
- Python 3.9 or newer. Nothing to install: standard library only.
- Optional: an Anthropic API key for the explanations (console.anthropic.com).
- Optional: a Statof MCP personal link for matches other than the daily free match (statof.com/mcp).

## Run it in two minutes (no account)
```
python fetch_stats.py --csv data/sample_matches.csv
python model.py
python prices.py --odds data/sample_odds.csv
python analyse.py            # skips politely without ANTHROPIC_API_KEY
python approve.py            # you type y for each bet you want logged
python track.py report
python scenario_calc.py
```

## Live data
```
export STATOF_MCP_KEY=sk_live_...     # only needed for matches other than today's free one
python fetch_stats.py --match <fixture id>
```

## The files
| File | What it does |
|---|---|
| common.py | Settings, the database, the run log, and the Claude helper with a schema check |
| fetch_stats.py | Team stats from the Statof MCP, or from a CSV |
| model.py | Negative binomial chances per line, with shrinkage towards the league average |
| prices.py | EV against bookmaker odds you enter; read only Polymarket prices |
| analyse.py | Claude explains each flag. It never changes the numbers |
| approve.py | The human gate and a capped stake |
| track.py | Results, closing line value and the scorecard |
| scenario_calc.py | What 10,000 a month really needs |
| config/leagues.json | Bankroll rules, threshold, leagues |

## Mac note
python.org Python on a Mac cannot open https until you run "Install Certificates.command" from the Python folder in Applications.

## Please read
18+ only. Betting can be addictive; if it stops being fun, stop. UK help: BeGambleAware.org. This is an educational example, not betting advice, and nothing here promises a profit. Use only licensed bookmakers where betting is legal for you.

## Licence
MIT, see LICENSE. Free to use and change; keep the copyright notice. The Statof data you fetch with it is covered by Statof's own terms, not by this licence.
