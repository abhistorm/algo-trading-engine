# Algo Trading Engine

A full **event-driven backtesting engine** in pure Python — the same architecture
used by professional quant systems (market → signal → order → fill event loop),
with three built-in strategies compared head-to-head: **ICT/SMC**, **MA Crossover**,
and **RSI Mean Reversion**.

> ⚠️ **Data note:** results below use **synthetic data** (regime-switching
> geometric Brownian motion, 4,000 bars) to validate the engine. They are not
> a claim about real-market performance. Plug in your own OHLC CSV via
> `engine.data.load_csv` for real backtests.

## Architecture

```
DataHandler ──MarketEvent──▶ Strategy ──SignalEvent──▶ Portfolio/RiskManager
     ▲                                                        │ OrderEvent
     │ (bar-by-bar, no look-ahead)                            ▼
     └──────────────────── FillEvent ◀── execution (commission modelled)
```

| Component | File | Responsibility |
|---|---|---|
| Events | `engine/events.py` | Market / Signal / Order / Fill dataclasses |
| Data handler | `engine/data.py` | Synthetic generator, CSV loader, bar streaming |
| Portfolio | `engine/portfolio.py` | Positions, cash, SL/TP intrabar checks, trade log |
| Risk manager | `engine/portfolio.py` | %-risk position sizing, max-drawdown halt |
| Analytics | `engine/analytics.py` | Sharpe, Sortino, Calmar, drawdown, profit factor |
| Engine | `engine/engine.py` | Event queue loop, forced SL/TP exits, final close-out |
| Strategies | `strategies/` | ICT/SMC, MA crossover, RSI mean reversion |

## Strategies

1. **ICT/SMC (MSS + FVG)** — market structure shift through a swing extreme with
   displacement, then a retracement entry into the fair value gap, 1:2 RR.
2. **MA Crossover (20/50)** — classic trend following, ATR-based stops, 1:2 RR.
3. **RSI Mean Reversion** — buy RSI crossing up from oversold (<30), sell crossing
   down from overbought (>70), 1:1.5 RR.

All strategies risk **1% of equity per trade**, pay **0.05% commission**, and the
risk manager halts new entries after a 25% drawdown from peak equity.

## Results (synthetic data, 4,000 bars, $10,000 start)

| Metric | ICT/SMC | MA Crossover | RSI Mean Reversion |
|---|---|---|---|
| Final equity | $10,740 | $10,791 | $8,942 |
| Total return | +7.40% | +7.91% | −10.58% |
| Sharpe ratio | **0.30** | 0.14 | −0.22 |
| Sortino ratio | 0.09 | 0.12 | −0.14 |
| Calmar ratio | **0.15** | 0.05 | −0.03 |
| Max drawdown | **−2.94%** | −9.12% | −25.02% |
| Trades | 11 | 84 | 89 |
| Win rate | **54.5%** | 36.9% | 38.2% |
| Profit factor | **2.95** | 1.21 | 0.90 |
| Expectancy | **+0.72R** | +0.08R | −0.06R |

ICT/SMC traded far less often but with the best risk-adjusted profile — highest
Sharpe, smallest drawdown, and +0.72R expectancy per trade.

### Equity curves
![Equity curves](docs/images/equity_curves.png)

### Drawdowns
![Drawdowns](docs/images/drawdowns.png)

### Block returns heatmap (best-Sharpe strategy)
![Returns heatmap](docs/images/returns_heatmap.png)

## Usage

```bash
pip install -r requirements.txt
python main.py                      # run comparison + regenerate charts
python -m unittest discover -s tests
```

Write your own strategy by implementing one method:

```python
from strategies.base import Strategy
from engine.events import SignalEvent

class MyStrategy(Strategy):
    name = "My Strategy"
    def on_market(self, event, history):   # history = bars up to now only
        if event.close > max(history["close"][-20:-1]):
            return SignalEvent(event.index, 1, stop_loss=event.close * 0.98,
                               take_profit=event.close * 1.04)
        return None
```

## Tests

10 unit tests covering no-look-ahead streaming, position sizing maths, SL/TP
logic, drawdown halt, RSI bounds and analytics — all passing.

## License

MIT
