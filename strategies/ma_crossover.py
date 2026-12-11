"""Moving-average crossover trend strategy with ATR stops."""
import numpy as np
from engine.events import SignalEvent
from .base import Strategy


class MACrossoverStrategy(Strategy):
    name = "MA Crossover (20/50)"

    def __init__(self, fast=20, slow=50, atr_mult=2.0, rr=2.0):
        self.fast, self.slow = fast, slow
        self.atr_mult, self.rr = atr_mult, rr
        self.prev_diff = None

    def on_market(self, event, history):
        closes = np.array(history["close"])
        if len(closes) < self.slow + 1:
            return None
        diff = closes[-self.fast:].mean() - closes[-self.slow:].mean()
        signal = None
        if self.prev_diff is not None:
            atr = self.atr(history)
            if self.prev_diff <= 0 < diff:
                stop = event.close - self.atr_mult * atr
                signal = SignalEvent(event.index, 1, stop_loss=stop,
                                     take_profit=event.close + self.rr * (event.close - stop))
            elif self.prev_diff >= 0 > diff:
                stop = event.close + self.atr_mult * atr
                signal = SignalEvent(event.index, -1, stop_loss=stop,
                                     take_profit=event.close - self.rr * (stop - event.close))
        self.prev_diff = diff
        return signal
