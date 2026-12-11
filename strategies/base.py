"""Strategy interface: implement on_market(event, history) -> SignalEvent|None.
history contains only bars up to and including the current bar (no look-ahead)."""
import numpy as np


class Strategy:
    name = "base"

    def on_market(self, event, history):
        raise NotImplementedError

    @staticmethod
    def atr(history, period=14):
        h = np.array(history["high"][-period:])
        l = np.array(history["low"][-period:])
        c = np.array(history["close"][-period - 1:-1]) if len(history["close"]) > period else h
        tr = np.maximum(h - l, np.abs(h - c))
        return float(tr.mean()) if len(tr) else 0.0
