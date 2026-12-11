"""ICT/SMC strategy: market structure shift + FVG retracement entry, 1:2 RR."""
import numpy as np
from engine.events import SignalEvent
from .base import Strategy


class ICTSMCStrategy(Strategy):
    name = "ICT/SMC (MSS + FVG)"

    def __init__(self, swing=5, rr=2.0):
        self.swing = swing
        self.rr = rr
        self.pending = None     # (direction, fvg_low, fvg_high, stop)

    def on_market(self, event, history):
        closes = history["close"]
        if len(closes) < 40:
            return None
        price = event.close
        # fill pending FVG retracement entry
        if self.pending:
            direction, lo, hi, stop = self.pending
            if lo <= price <= hi:
                self.pending = None
                risk = abs(price - stop)
                return SignalEvent(event.index, direction, stop_loss=stop,
                                   take_profit=price + direction * self.rr * risk)
            if (direction == 1 and price < stop) or (direction == -1 and price > stop):
                self.pending = None
            else:
                return None
        h = np.array(history["high"]); l = np.array(history["low"]); c = np.array(closes)
        s = self.swing
        # last confirmed swing high/low (excluding most recent s bars)
        swing_high = h[-40:-s].max()
        swing_low = l[-40:-s].min()
        # bullish MSS: close breaks swing high with displacement + bullish FVG
        if c[-1] > swing_high and c[-1] > history["open"][-1]:
            if l[-1] > h[-3]:   # bullish FVG between bar -3 high and bar -1 low
                self.pending = (1, h[-3], l[-1], l[-3:].min())
        elif c[-1] < swing_low and c[-1] < history["open"][-1]:
            if h[-1] < l[-3]:   # bearish FVG
                self.pending = (-1, h[-1], l[-3], h[-3:].max())
        return None
