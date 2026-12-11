"""Portfolio + risk manager: position sizing, SL/TP, equity tracking."""
import numpy as np
from .events import OrderEvent, FillEvent


class RiskManager:
    def __init__(self, risk_per_trade=0.01, max_drawdown_halt=0.25):
        self.risk_per_trade = risk_per_trade
        self.max_drawdown_halt = max_drawdown_halt
        self.peak_equity = None
        self.halted = False

    def position_size(self, equity, price, stop_loss):
        if stop_loss is None or abs(price - stop_loss) < 1e-9:
            return equity * 0.1 / price          # fallback: 10% notional
        risk_amount = equity * self.risk_per_trade
        return risk_amount / abs(price - stop_loss)

    def check_halt(self, equity):
        self.peak_equity = equity if self.peak_equity is None else max(self.peak_equity, equity)
        if equity < self.peak_equity * (1 - self.max_drawdown_halt):
            self.halted = True
        return self.halted


class Portfolio:
    def __init__(self, initial_capital=10000.0, commission_rate=0.0005,
                 risk_manager=None):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.commission_rate = commission_rate
        self.risk = risk_manager or RiskManager()
        self.position = 0.0          # signed quantity
        self.entry_price = None
        self.stop_loss = None
        self.take_profit = None
        self.equity_curve = []
        self.trades = []
        self._open_trade = None

    def equity(self, price):
        return self.cash + self.position * price

    def on_signal(self, signal, price):
        """Convert a SignalEvent into an OrderEvent (or None)."""
        if self.risk.halted and signal.direction != 0:
            return None
        if signal.direction == 0:
            if self.position == 0:
                return None
            return OrderEvent(signal.index, -int(np.sign(self.position)),
                              abs(self.position), price)
        if self.position != 0 and np.sign(self.position) == signal.direction:
            return None              # already in that direction
        qty = self.risk.position_size(self.equity(price), price, signal.stop_loss)
        if self.position != 0:
            qty += abs(self.position)   # flip: close + open
        return OrderEvent(signal.index, signal.direction, qty, price,
                          signal.stop_loss, signal.take_profit)

    def on_order(self, order):
        commission = order.quantity * order.price * self.commission_rate
        return FillEvent(order.index, order.direction, order.quantity,
                         order.price, commission)

    def on_fill(self, fill):
        signed = fill.direction * fill.quantity
        # close (part of) existing position first
        if self.position != 0 and np.sign(signed) != np.sign(self.position):
            close_qty = min(abs(signed), abs(self.position))
            pnl = close_qty * (fill.price - self.entry_price) * np.sign(self.position)
            self.trades.append({**self._open_trade, "exit_index": fill.index,
                                "exit_price": fill.price, "pnl": pnl,
                                "r_multiple": pnl / self._open_trade["risk_amount"]
                                if self._open_trade["risk_amount"] else 0.0})
            self.position += np.sign(signed) * close_qty
            signed -= np.sign(signed) * close_qty
            if self.position == 0:
                self.entry_price = self.stop_loss = self.take_profit = None
                self._open_trade = None
        self.cash -= fill.direction * fill.quantity * fill.price + fill.commission
        if signed != 0:
            if self.position == 0:
                self.entry_price = fill.price
                risk_amount = abs(fill.price - (self._pending_sl or fill.price)) * abs(signed)
                self._open_trade = {"entry_index": fill.index, "entry_price": fill.price,
                                    "direction": int(np.sign(signed)),
                                    "quantity": abs(signed), "risk_amount": risk_amount}
                self.stop_loss, self.take_profit = self._pending_sl, self._pending_tp
            self.position += signed

    _pending_sl = None
    _pending_tp = None

    def check_sl_tp(self, event):
        """Intrabar stop-loss / take-profit check. Returns exit price or None."""
        if self.position == 0:
            return None
        if self.position > 0:
            if self.stop_loss and event.low <= self.stop_loss:
                return self.stop_loss
            if self.take_profit and event.high >= self.take_profit:
                return self.take_profit
        else:
            if self.stop_loss and event.high >= self.stop_loss:
                return self.stop_loss
            if self.take_profit and event.low <= self.take_profit:
                return self.take_profit
        return None

    def mark(self, price):
        eq = self.equity(price)
        self.equity_curve.append(eq)
        self.risk.check_halt(eq)
        return eq
