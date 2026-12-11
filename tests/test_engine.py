import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from engine.data import generate_synthetic_ohlc, DataHandler
from engine.engine import BacktestEngine
from engine.portfolio import Portfolio, RiskManager
from engine.analytics import max_drawdown, sharpe_ratio, performance_report
from engine.events import SignalEvent, MarketEvent
from strategies.ma_crossover import MACrossoverStrategy
from strategies.rsi_mean_reversion import RSIMeanReversionStrategy, rsi
from strategies.ict_smc import ICTSMCStrategy


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.bars = generate_synthetic_ohlc(1500, seed=7)

    def test_synthetic_data_shapes(self):
        for k in ("open", "high", "low", "close", "volume"):
            self.assertEqual(len(self.bars[k]), 1500)
        self.assertTrue(np.all(self.bars["high"] >= self.bars["low"]))

    def test_no_lookahead_history(self):
        dh = DataHandler(self.bars)
        for i, ev in enumerate(dh.stream()):
            self.assertEqual(len(dh.history["close"]), i + 1)
            if i > 5:
                break

    def test_backtest_runs_all_strategies(self):
        for strat in (ICTSMCStrategy(), MACrossoverStrategy(), RSIMeanReversionStrategy()):
            eng = BacktestEngine(self.bars, strat)
            report = eng.run()
            self.assertEqual(len(eng.portfolio.equity_curve), 1500)
            self.assertIn("sharpe", report)
            self.assertEqual(eng.portfolio.position, 0)  # closed at end

    def test_position_sizing_risk(self):
        rm = RiskManager(risk_per_trade=0.01)
        qty = rm.position_size(equity=10000, price=100, stop_loss=95)
        self.assertAlmostEqual(qty, 20.0)  # risk $100 / $5 stop distance

    def test_max_drawdown(self):
        mdd, _ = max_drawdown([100, 120, 60, 90])
        self.assertAlmostEqual(mdd, -0.5)

    def test_sharpe_flat_equity(self):
        self.assertEqual(sharpe_ratio([100] * 50), 0.0)

    def test_rsi_bounds(self):
        up = list(np.linspace(100, 200, 40))
        self.assertGreater(rsi(up), 90)
        down = list(np.linspace(200, 100, 40))
        self.assertLess(rsi(down), 10)

    def test_sl_tp_long(self):
        p = Portfolio()
        p.position, p.entry_price = 10, 100
        p.stop_loss, p.take_profit = 95, 110
        ev = MarketEvent(0, "t", 100, 101, 94, 96, 1000)
        self.assertEqual(p.check_sl_tp(ev), 95)
        ev2 = MarketEvent(1, "t", 100, 111, 99, 108, 1000)
        self.assertEqual(p.check_sl_tp(ev2), 110)

    def test_drawdown_halt(self):
        rm = RiskManager(max_drawdown_halt=0.25)
        self.assertFalse(rm.check_halt(10000))
        self.assertTrue(rm.check_halt(7000))

    def test_report_fields(self):
        rep = performance_report([10000, 10100, 9900, 10500], [], 10000)
        for k in ("sharpe", "sortino", "calmar", "max_drawdown_pct", "win_rate_pct"):
            self.assertIn(k, rep)


if __name__ == "__main__":
    unittest.main()
