"""code/scenario_calc.py: what does 10,000 a month really need? Change the numbers and rerun."""
TARGET = 10_000          # monthly profit target
ROIS = [0.02, 0.05, 0.10]
AVG_STAKE = 100
SUB_PRICE = 15           # monthly subscription
CONVERSION = 0.02        # engaged followers who pay

print("BETTING: turnover needed for", f"{TARGET:,} a month")
for roi in ROIS:
    turnover = TARGET / roi
    print(f"  ROI {roi:.0%}: turnover {turnover:,.0f} = {turnover / AVG_STAKE:,.0f} bets at {AVG_STAKE} each")

subs = TARGET / SUB_PRICE
print("\nCONTENT: subscribers needed")
print(f"  {TARGET:,} / {SUB_PRICE} = {subs:,.0f} paying subscribers")
print(f"  at {CONVERSION:.0%} conversion: {subs / CONVERSION:,.0f} engaged followers")
