# BTC 4h scalp bot — make.fun btc-race-4h-20261201-1000

Entry for "BTC scalp race on 1-minute bars: race a trading bot live for 4 hours"
($100, 50 paid places, deadline 2 Dec 2026 17:00 WIB). Paper trading only;
the bot trades cbBTC/USDC on 1-minute bars, starting from $1,000 paper USDC.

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
