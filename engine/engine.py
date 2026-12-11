"""Event-driven backtest loop: Market -> Signal -> Order -> Fill."""
from collections import deque
from .data import DataHandler
from .events import SignalEvent
from .portfolio import Portfolio
from .analytics import performance_report


class BacktestEngine:
    def __init__(self, bars, strategy, initial_capital=10000.0,
                 commission_rate=0.0005, risk_manager=None):
        self.data = DataHandler(bars)
        self.strategy = strategy
        self.portfolio = Portfolio(initial_capital, commission_rate, risk_manager)
        self.initial_capital = initial_capital
        self.events_processed = 0

    def run(self):
        queue = deque()
        for market_event in self.data.stream():
            queue.append(market_event)
            while queue:
                event = queue.popleft()
                self.events_processed += 1
                if event.type == "MARKET":
                    exit_price = self.portfolio.check_sl_tp(event)
                    if exit_price is not None:
                        queue.append(SignalEvent(event.index, 0))
                        self._forced_exit_price = exit_price
                    signal = self.strategy.on_market(event, self.data.history)
                    if signal is not None:
                        queue.append(signal)
                    self.portfolio.mark(event.close)
                elif event.type == "SIGNAL":
                    price = self.data.history["close"][-1]
                    if event.direction == 0 and getattr(self, "_forced_exit_price", None):
                        price = self._forced_exit_price
                        self._forced_exit_price = None
                    order = self.portfolio.on_signal(event, price)
                    if order is not None:
                        self.portfolio._pending_sl = order.stop_loss
                        self.portfolio._pending_tp = order.take_profit
                        queue.append(order)
                elif event.type == "ORDER":
                    queue.append(self.portfolio.on_order(event))
                elif event.type == "FILL":
                    self.portfolio.on_fill(event)
        # close any open position at final price
        if self.portfolio.position != 0:
            last = self.data.history["close"][-1]
            sig = SignalEvent(self.data.n - 1, 0)
            order = self.portfolio.on_signal(sig, last)
            if order:
                self.portfolio.on_fill(self.portfolio.on_order(order))
            self.portfolio.equity_curve[-1] = self.portfolio.equity(last)
        return performance_report(self.portfolio.equity_curve,
                                  self.portfolio.trades, self.initial_capital)
