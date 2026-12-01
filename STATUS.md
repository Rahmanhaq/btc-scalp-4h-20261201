# STATUS — btc-race-4h-20261201-1000

Entry repo: https://github.com/Rahmanhaq/btc-scalp-4h-20261201
Competition: btc-race-4h-20261201-1000 — "BTC scalp race on 1-minute bars:
race a trading bot live for 4 hours". $100, 50 paid places. Deadline submit:
2 Dec 2026 17:00 WIB. Final window 2 Dec 17:15 WIB, result due 2026-12-24.
Anchor: drand round 34442465 (>= R_min 34438612). LICENSE MIT.

## Strategy (fresh build for this race, "investor + pacer" lot system)

- INVESTOR: $150 slices, buy when 60m return >= +80 bps AND (30m >= +30 bps
  OR 15m dip <= -10 bps); adds only while held lots are >= breakeven; max
  position $900 (keeps a $120 pacer reserve in cash). Exits: full exit on
  60m <= -100 bps; -120 bps trailing stop from peak close; one lot out at
  +125 bps gain.
- PACER (guardrail insurance): while own rolling-240-bar trade count < 24,
  one $120 lot at a time: buy on 5m dip <= -30 bps, or after 5 idle bars on a
  flat tape (15m <= +5 bps) or a steady rise (60m >= +50 bps, 15m <= +20 bps);
  exit +20 / -15 bps / 6 bars. Converts to investor lot if 60m >= +80 bps
  and 30m >= +30 bps while held.
- All integer/float deterministic, stdlib only, no clock/env/random.

## Why this shape (measured on this window before building)

- Dev window 30 Nov 10:00 UTC – 1 Dec 10:00 UTC: +2.90% total, H1 -0.44%,
  H2 +3.35%. Buy-and-hold +$25.32 (1 trade, fails guardrail).
- Momentum is regime-dependent: r30>=40 & r60>=50 has fwd60 -68 bps in H1
  but +14 bps in H2. Triple confirmation + a high 60m bar (+80) is what
  keeps the bot out of the choppy half (investor-only: H1 +$0.12).
- 1m-bar edges are tiny (dip reversion ~+3 bps, momentum ~+15 bps/hour)
  vs ~16 bps per full-size round trip: frequent big trades cannot win.
  The pacer is pure insurance at ~-$0.21/round trip; the investor must
  out-earn it.
- Protocol trap found while testing: a partial sell must be worth >= $100,
  so a $100 lot that loses value cannot be sold partially at all. Pacer
  lots are $120 for that reason.

## Local verification (simulator calibrated EXACTLY vs grade-local on the
## buy-and-hold baseline: net PnL 25.315108, fees 0.810291, DD 0.033054878)

Simulator (exact fill math, kit dataset) — final parameters:

- Dev FULL: net PnL **+10.51 USDC**, 142 trades, max DD 0.96%, fees 7.06, 0 rejected
- Dev halves: H1 -6.95 (71 trades), H2 +13.01 (72 trades)
- Dev 240-bar slices (fresh start each, like the race window): -4.0/25t,
  -2.9/24t, -0.6/26t, -6.7/24t, -1.5/24t, -1.9/24t — **all >= 20 trades**
- Out-of-sample windows (other races' dev data, never tuned on):
  29 Nov 4h: -4.93 (141 trades, worst slice 23t); 30 Nov 24h: -5.85
  (142 trades, worst slice 24t)
- Synthetic 240-bar windows: flat -2.21/24t; steady -2% down -2.94/24t;
  steady +2% up -0.61/10t (zero-noise case: no dips, pacer starved —
  unrealistic, real bars always have 1m noise).

## Honest caveats

- Dev gate (net PnL > 0 on the dev window) is passed in simulation, but
  the final 4h window is unseen: the expected race outcome is roughly
  -$2 to +$13 depending on regime, with a worst tested slice of -$10.00
  (top-chase into a gradual reversal). Prizes go to the 50 highest race
  PnLs even if negative, so a small loss with guardrails met can still
  place — but there is no guarantee.
- The previous 4h race (29 Nov) taught the same lesson: dev +$7.54 did
  not hold in the final window (-$12.43, rank 3,808/5,592). This entry was
  therefore chosen for robustness across splits and other windows, not for
  the highest dev PnL (a dev-only optimum reached +$30 but failed
  guardrails in most 240-bar windows).
## Local verification (official kit grader)

`node cli/makefun.mjs grade-local --kit . --bot <entry> --driver process`
(python3.13 on PATH), run on commit 505fca9a28a53762f9144e28a71a96744744e95f:

- status: finished, error: None
- net PnL: **+10.509993 USDC** (return 0.010510) — dev gate PASSED (> 0)
- trades: **142**, win rate 0.212, max drawdown: **0.96%**, exposure 0.292,
  Sharpe 0.0243, 0 rejected, fees 7.061655 USDC (at 2x fees: +3.41 USDC)
- guardrails: **met** (trades ok, symbols ok, drawdown ok)
- determinism: **L1 regrade reproduced byte for byte** — action_log_sha256:
  03d6b991adb36cd43185f859a186fa48a8258d0e7573fe4a3276f25e48a5b977
- result_sha256: 6058aaa25f2e9213644c40a9422aeea2c0c9b9fa495ffc665f655472cdc92d85
  (moves only with the grader's own node version, not the score — same
  cosmetic note as every process-driver run here)
- eligible: ranked yes (prize/efficiency need the transcript bundle, which
  is built at submit time in the main session)
- The real bot was also replayed through the exact-fill simulator on the
  full window, both halves and all six 240-bar slices: identical numbers
  (FULL +10.51/142 trades/DD 0.96%; slices 24–26 trades each).
- NOTE: only STATUS.md changed after commit 505fca9, so the graded bot
  code and these grade-local numbers are identical for any later HEAD.
