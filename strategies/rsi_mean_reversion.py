"""RSI mean-reversion strategy: buy oversold, sell overbought, ATR stops."""
import numpy as np
from engine.events import SignalEvent
from .base import Strategy


def rsi(closes, period=14):
    closes = np.asarray(closes, float)
    if len(closes) < period + 1:
        return 50.0
    diffs = np.diff(closes[-(period + 1):])
    gains = diffs[diffs > 0].sum() / period
    losses = -diffs[diffs < 0].sum() / period
    if losses == 0:
        return 100.0
    return 100 - 100 / (1 + gains / losses)


class RSIMeanReversionStrategy(Strategy):
    name = "RSI Mean Reversion"

    def __init__(self, period=14, oversold=30, overbought=70, atr_mult=1.5, rr=1.5):
        self.period, self.oversold, self.overbought = period, oversold, overbought
        self.atr_mult, self.rr = atr_mult, rr
        self.prev_rsi = None

    def on_market(self, event, history):
        if len(history["close"]) < self.period + 2:
            return None
        cur = rsi(history["close"], self.period)
        signal = None
        if self.prev_rsi is not None:
            atr = self.atr(history)
            if self.prev_rsi < self.oversold <= cur:
                stop = event.close - self.atr_mult * atr
                signal = SignalEvent(event.index, 1, stop_loss=stop,
                                     take_profit=event.close + self.rr * (event.close - stop))
            elif self.prev_rsi > self.overbought >= cur:
                stop = event.close + self.atr_mult * atr
                signal = SignalEvent(event.index, -1, stop_loss=stop,
                                     take_profit=event.close - self.rr * (stop - event.close))
        self.prev_rsi = cur
        return signal
