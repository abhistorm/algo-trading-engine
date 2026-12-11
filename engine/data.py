"""Data handlers: synthetic OHLC generator + CSV loader, bar-by-bar streaming."""
import csv
import numpy as np
from .events import MarketEvent


def generate_synthetic_ohlc(n_bars=4000, seed=42, start_price=100.0):
    """Regime-switching geometric Brownian motion. SYNTHETIC data, for
    engine validation only -- not real market data."""
    rng = np.random.default_rng(seed)
    # regimes: (drift, vol) trending up / ranging / trending down / volatile
    regimes = [(0.0012, 0.008), (0.0, 0.006), (-0.0010, 0.009), (0.0003, 0.016)]
    closes = [start_price]
    regime = 0
    for i in range(n_bars - 1):
        if rng.random() < 0.01:
            regime = int(rng.integers(0, len(regimes)))
        drift, vol = regimes[regime]
        closes.append(closes[-1] * np.exp(drift + vol * rng.standard_normal()))
    closes = np.array(closes)
    opens = np.concatenate([[start_price], closes[:-1]])
    spread = np.abs(rng.standard_normal(n_bars)) * 0.004 * closes
    highs = np.maximum(opens, closes) + spread
    lows = np.minimum(opens, closes) - spread
    volumes = rng.integers(500, 5000, n_bars).astype(float)
    return {"open": opens, "high": highs, "low": lows,
            "close": closes, "volume": volumes}


class DataHandler:
    """Streams bars one at a time as MarketEvents (no look-ahead)."""

    def __init__(self, bars):
        self.bars = bars
        self.n = len(bars["close"])
        self.history = {k: [] for k in bars}

    def stream(self):
        for i in range(self.n):
            for k in self.bars:
                self.history[k].append(float(self.bars[k][i]))
            yield MarketEvent(i, f"bar-{i}", float(self.bars["open"][i]),
                              float(self.bars["high"][i]), float(self.bars["low"][i]),
                              float(self.bars["close"][i]), float(self.bars["volume"][i]))

    def arrays(self):
        return {k: np.array(v) for k, v in self.history.items()}


def load_csv(path):
    cols = {"open": [], "high": [], "low": [], "close": [], "volume": []}
    with open(path) as f:
        for row in csv.DictReader(f):
            for k in cols:
                cols[k].append(float(row.get(k, 0) or 0))
    return {k: np.array(v) for k, v in cols.items()}
