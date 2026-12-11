"""Event types flowing through the engine (market -> signal -> order -> fill)."""
from dataclasses import dataclass


@dataclass
class MarketEvent:
    index: int
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    type: str = "MARKET"


@dataclass
class SignalEvent:
    index: int
    direction: int          # +1 long, -1 short, 0 flat/exit
    strength: float = 1.0
    stop_loss: float = None
    take_profit: float = None
    type: str = "SIGNAL"


@dataclass
class OrderEvent:
    index: int
    direction: int
    quantity: float
    price: float
    stop_loss: float = None
    take_profit: float = None
    type: str = "ORDER"


@dataclass
class FillEvent:
    index: int
    direction: int
    quantity: float
    price: float
    commission: float
    type: str = "FILL"
