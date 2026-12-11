"""Performance analytics: Sharpe, Sortino, Calmar, drawdown, trade stats."""
import numpy as np


def max_drawdown(equity):
    equity = np.asarray(equity, dtype=float)
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / peak
    return float(dd.min()), dd


def sharpe_ratio(equity, bars_per_year=252):
    r = np.diff(np.asarray(equity, float)) / np.asarray(equity, float)[:-1]
    return float(r.mean() / r.std() * np.sqrt(bars_per_year)) if r.std() > 0 else 0.0


def sortino_ratio(equity, bars_per_year=252):
    r = np.diff(np.asarray(equity, float)) / np.asarray(equity, float)[:-1]
    downside = r[r < 0]
    dd = downside.std() if len(downside) else 0.0
    return float(r.mean() / dd * np.sqrt(bars_per_year)) if dd > 0 else 0.0


def calmar_ratio(equity, bars_per_year=252):
    equity = np.asarray(equity, float)
    years = len(equity) / bars_per_year
    cagr = (equity[-1] / equity[0]) ** (1 / years) - 1 if years > 0 else 0.0
    mdd, _ = max_drawdown(equity)
    return float(cagr / abs(mdd)) if mdd != 0 else 0.0


def performance_report(equity, trades, initial_capital):
    equity = np.asarray(equity, float)
    mdd, _ = max_drawdown(equity)
    pnls = np.array([t["pnl"] for t in trades]) if trades else np.array([])
    wins = pnls[pnls > 0]
    losses = pnls[pnls <= 0]
    return {
        "final_equity": float(equity[-1]),
        "total_return_pct": float((equity[-1] / initial_capital - 1) * 100),
        "sharpe": sharpe_ratio(equity),
        "sortino": sortino_ratio(equity),
        "calmar": calmar_ratio(equity),
        "max_drawdown_pct": mdd * 100,
        "num_trades": len(trades),
        "win_rate_pct": float(len(wins) / len(pnls) * 100) if len(pnls) else 0.0,
        "profit_factor": float(wins.sum() / abs(losses.sum())) if len(losses) and losses.sum() != 0 else float("inf"),
        "expectancy_r": float(np.mean([t["r_multiple"] for t in trades])) if trades else 0.0,
        "avg_win": float(wins.mean()) if len(wins) else 0.0,
        "avg_loss": float(losses.mean()) if len(losses) else 0.0,
    }
