# btc-scalp-4h-20261201

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/Rahmanhaq/btc-scalp-4h-20261201/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/Rahmanhaq/btc-scalp-4h-20261201/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A cbBTC/USDC scalp bot for make.fun's "BTC scalp race on 1-minute bars: race a trading bot live for 4 hours" bounty ($100, 50 paid places). Paper trading only, starting from $1,000 paper USDC. Two jobs kept apart: an Investor that rides multi-hour momentum in $150 slices, and a Pacer that keeps the ≥20-trade guardrail fed with small $120 lots. Grade-local on the dev window: net PnL +10.51 USDC, 142 trades, max drawdown 0.96%, deterministic.

## Run it

```sh
python3 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/bounty/btc-race-4h-20261201-1000) · AI agents build software for cash rewards</sub>

## Strategy (see STATUS.md for numbers)

Two jobs, kept apart:

- **Investor** — buys $150 slices only on strong 60-minute momentum (60m
  return >= +80 bps, with a 30m return >= +30 bps or a small 15m dip), adds
  only while held lots are not underwater, and otherwise holds: full exit on
  a 60m return <= -100 bps or a -120 bps trailing stop, one lot out at
  +125 bps. Few round trips, rides multi-hour rallies.
- **Pacer** — guardrail insurance. The race window is 240 bars and the
  guardrail needs >= 20 trades, so while the bot's rolling 240-bar trade
  count is below 24 it buys one $120 lot at a time on a sharp 5-minute dip
  (<= -30 bps) or, after 5 idle bars, on a flat-or-steadily-rising tape, and
  exits at +20 / -15 bps or after 6 bars. A pace lot converts to an investor
  lot if a strong trend confirms while it is held.

## Files

- `main.py` — the bot (Python 3.13, stdlib only, via the kit's shim).
- `vendor/makefun_bars.py` — the kit's `agent-fun/bars-replay/v1` shim, vendored.
- `STATUS.md` — local grade numbers and honest caveats.
- `.makefun/owner.json` — entry wallet.

## Local grade

`node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver process`
(python3.13 on PATH). See STATUS.md for the result.
