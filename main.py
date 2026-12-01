"""BTC 4h scalp bot for make.fun btc-race-4h-20261201-1000.

Design (two jobs, kept apart):
- INVESTOR: buys $150 slices of cbBTC only on strong 60-minute momentum
  (60m return >= +80 bps, confirmed by a 30m return >= +30 bps or a small
  15m dip), adds only while the lots already held are not underwater, and
  otherwise HOLDS: it exits everything only on a 60m return <= -100 bps, on
  a -120 bps trailing stop from the peak close, or one lot at a time once a
  lot is up +125 bps. The money is riding a multi-hour rally in as few round
  trips as possible: a full-size round trip costs ~16 bps, while the
  1-minute-bar edges are only a few bps.
- PACER: guardrail insurance. The race window is 240 bars and the guardrail
  needs >= 20 trades there, so while the bot's own rolling 240-bar trade
  count is below 24 it buys one $120 lot at a time on a sharp 5-minute dip
  (<= -30 bps) or, after 5 idle bars, on a flat-or-steadily-rising tape, and
  exits it at +20 / -15 bps or after 6 bars. If a strong trend confirms
  while a pace lot is held, the lot converts to an investor lot and rides.
  Pace lots are $120 (not $100) because a partial sell must still be worth
  >= $100 after the lot loses value; $100 lots that dip below $100 in value
  cannot be sold partially at all.

Everything is integer/float-deterministic: no clock, no environment, no
unseeded randomness. Standard library only, via the kit's makefun_bars shim.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# --- tuned constants (swept in simulation; see STATUS.md) ---
MIN_NOTIONAL = 100_000_000      # $100, protocol minimum per order
INV_SLICE = 150_000_000         # $150 investor slice
PACE_SLICE = 120_000_000        # $120 pacer lot
MAX_POS = 900_000_000           # $900 max investor position value
BUY60 = 80                      # investor entry: 60m return >= +80 bps
MOM30 = 30                      # investor entry: 30m return >= +30 bps
DIP15 = -10                     # investor entry: or 15m dip <= -10 bps
ADD_GAIN = 0                    # adds only while held lots are >= breakeven
EXIT60 = -100                   # full exit: 60m return <= -100 bps
TRAIL = 120                     # full exit: -120 bps from peak close
TAKE_GAIN = 125                 # scale out one lot at +125 bps
GAP = 5                         # minimum bars between investor buys
PACE240 = 24                    # pacer target: trades per rolling 240 bars
PDIP = -30                      # pacer entry: 5m dip <= -30 bps
PTP = 20                        # pacer exit: +20 bps
PSL = 15                        # pacer exit: -15 bps
PN = 6                          # pacer exit: after 6 bars
PFB_IDLE = 5                    # pacer fallback: after 5 idle bars
HISTORY = 61                    # bars of history needed before trading

# --- module state (deterministic; no clock / env / randomness) ---
closes = []                     # closes, oldest first
lots = []                       # {qty, price, seq, kind, pending?}
trade_seqs = []                 # seqs of decided orders (buys + sells)
last_inv_buy = -100
last_inv_sell = -100
last_trade = -100
peak = 0
prev_qty = 0


def ret_bps(n):
    """Return over the last n bars, in bps (float, like the simulator)."""
    if len(closes) <= n:
        return None
    return (closes[-1] / closes[-1 - n] - 1) * 10000


def note(seq):
    trade_seqs.append(seq)
    global last_trade
    last_trade = seq


def on_batch(state, batch):
    global last_inv_buy, last_inv_sell, last_trade, peak, prev_qty
    seq = state.seq
    close = state.close(SYMBOL)
    if close is not None:
        closes.append(close)
    holding = state.positions.get(SYMBOL)
    qty = holding.qty if holding else 0
    cash = state.cash
    qty_start = qty
    orders = []

    # Sync lots with the real position (fills of last bar's orders are in).
    if qty == 0:
        lots.clear()
    else:
        total_lot = sum(l["qty"] for l in lots)
        if total_lot > qty:
            excess = total_lot - qty
            while excess > 0 and lots:
                first = lots[0]
                take = min(excess, first["qty"])
                first["qty"] -= take
                excess -= take
                if first["qty"] <= 0:
                    lots.pop(0)

    def sell_qty(q):
        q = min(q, qty)
        if q > 0 and state.value(SYMBOL, q, close) >= MIN_NOTIONAL:
            orders.append({"side": "sell", "symbol": SYMBOL, "qty": q,
                           "max_slippage_bps": 100})
            note(seq)
            return q
        return 0

    def buy_slice(amt):
        if cash >= amt:
            orders.append({"side": "buy", "symbol": SYMBOL,
                           "notional_quote_units": amt,
                           "max_slippage_bps": 100})
            note(seq)
            return True
        return False

    if not state.warming_up and close is not None and len(closes) >= HISTORY:
        r60 = ret_bps(60)
        r30 = ret_bps(30)
        r15 = ret_bps(15)
        r5 = ret_bps(5)
        pos_val = state.value(SYMBOL, qty, close) if qty else 0

        # ---- pacer lot exits (with conversion to investor on trend) ----
        done = False
        for lot in list(lots):
            if lot["kind"] != "pace":
                continue
            if r60 is not None and r30 is not None and r60 >= BUY60 and r30 >= MOM30:
                lot["kind"] = "inv"
                continue
            gain = (close - lot["price"]) * 10000 // lot["price"] if lot["price"] else 0
            if gain >= PTP or gain <= -PSL or seq - lot["seq"] >= PN:
                if sell_qty(lot["qty"]):
                    lots.remove(lot)
                    done = True
                    break
        if not done:
            # ---- investor trailing stop (investor lots only) ----
            inv_lots = [l for l in lots if l["kind"] == "inv"]
            if inv_lots:
                if close > peak:
                    peak = close
                if peak and (peak - close) * 10000 // peak >= TRAIL:
                    sold = sell_qty(sum(l["qty"] for l in inv_lots))
                    if sold:
                        for l in list(inv_lots):
                            lots.remove(l)
                        peak = 0
                        done = True
            else:
                peak = 0
        if not done:
            # ---- investor full exit on trend break ----
            if qty > 0 and r60 is not None and r60 <= EXIT60:
                if sell_qty(qty):
                    lots.clear()
                    done = True
        if not done and qty > 0:
            # ---- investor scale-out: oldest lot up >= TAKE_GAIN ----
            for lot in list(lots):
                if lot["kind"] != "inv":
                    continue
                gain = (close - lot["price"]) * 10000 // lot["price"] if lot["price"] else 0
                if gain >= TAKE_GAIN:
                    if sell_qty(lot["qty"]):
                        lots.remove(lot)
                        last_inv_sell = seq
                        done = True
                    break
        if not done:
            # ---- pacer buy: one lot at a time, only while behind pace ----
            recent240 = [s for s in trade_seqs if seq - s <= 240]
            behind = len(recent240) < PACE240
            has_pace = any(l["kind"] == "pace" for l in lots)
            if behind and not has_pace:
                if r5 is not None and r5 <= PDIP:
                    if buy_slice(PACE_SLICE):
                        lots.append({"qty": 0, "price": close, "seq": seq,
                                     "kind": "pace", "pending": True})
                        done = True
                elif (seq - last_trade >= PFB_IDLE and r15 is not None
                        and (r15 <= 5 or (r60 is not None and r60 >= 50 and r15 <= 20))):
                    if buy_slice(PACE_SLICE):
                        lots.append({"qty": 0, "price": close, "seq": seq,
                                     "kind": "pace", "pending": True})
                        done = True
        if not done:
            # ---- investor buy: slices on strong momentum, adds only in profit ----
            if (pos_val < MAX_POS and cash >= INV_SLICE + PACE_SLICE
                    and seq - last_inv_buy >= GAP):
                held = [l for l in lots if l["kind"] == "inv" and l["qty"] > 0]
                held_qty = sum(l["qty"] for l in held)
                avg = (sum(l["price"] * l["qty"] for l in held) // held_qty
                       if held_qty else 0)
                held_gain = (close - avg) * 10000 // avg if avg else 0
                if not (held and held_gain < ADD_GAIN):
                    if r60 is not None and r60 >= BUY60:
                        dip = r15 is not None and r15 <= DIP15
                        mom = r30 is not None and r30 >= MOM30
                        if dip or mom:
                            if buy_slice(INV_SLICE):
                                lots.append({"qty": 0, "price": close, "seq": seq,
                                             "kind": "inv", "pending": True})
                                last_inv_buy = seq

    # Fill attribution for last bar's buy (same timing as the simulator:
    # the lot becomes visible one bar after its fill). A pending lot still
    # unfilled two bars after its buy was decided means the buy was
    # rejected: drop it so it cannot block the pacer forever.
    dq = qty_start - prev_qty
    if dq > 0:
        for lot in lots:
            if lot.get("pending"):
                lot["qty"] = dq
                lot.pop("pending", None)
                break
    elif dq == 0:
        # A pending lot with no fill two bars after its buy was decided
        # means the buy was rejected: drop it so it cannot block the pacer.
        # (One bar of grace: the fill only lands at the next bar's open.)
        for lot in list(lots):
            if lot.get("pending") and seq - lot["seq"] >= 2:
                lots.remove(lot)
                break
    prev_qty = qty_start
    return orders


makefun_bars.run(on_batch)
