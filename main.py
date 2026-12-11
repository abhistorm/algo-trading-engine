"""Run all strategies on synthetic data, print comparison, save charts.

NOTE: data is SYNTHETIC (regime-switching GBM) -- for engine validation,
not a claim about real-market performance.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from engine.data import generate_synthetic_ohlc
from engine.engine import BacktestEngine
from engine.analytics import max_drawdown
from strategies.ict_smc import ICTSMCStrategy
from strategies.ma_crossover import MACrossoverStrategy
from strategies.rsi_mean_reversion import RSIMeanReversionStrategy

IMG = os.path.join(os.path.dirname(__file__), "docs", "images")
os.makedirs(IMG, exist_ok=True)


def main():
    bars = generate_synthetic_ohlc(n_bars=4000, seed=42)
    strategies = [ICTSMCStrategy(), MACrossoverStrategy(), RSIMeanReversionStrategy()]
    results = {}
    for strat in strategies:
        engine = BacktestEngine(bars, strat)
        report = engine.run()
        results[strat.name] = (report, np.array(engine.portfolio.equity_curve))
        print(f"\n=== {strat.name} ===")
        for k, v in report.items():
            print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")

    # equity curves
    plt.figure(figsize=(11, 5))
    for name, (_, eq) in results.items():
        plt.plot(eq, label=name, lw=1.4)
    plt.axhline(10000, color="gray", ls="--", lw=0.8)
    plt.title("Equity Curves — Strategy Comparison (synthetic data)")
    plt.xlabel("Bar"); plt.ylabel("Equity ($)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(f"{IMG}/equity_curves.png", dpi=130); plt.close()

    # drawdowns
    plt.figure(figsize=(11, 4.5))
    for name, (_, eq) in results.items():
        _, dd = max_drawdown(eq)
        plt.fill_between(range(len(dd)), dd * 100, alpha=0.35, label=name)
    plt.title("Drawdown (%) — Strategy Comparison (synthetic data)")
    plt.xlabel("Bar"); plt.ylabel("Drawdown (%)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(f"{IMG}/drawdowns.png", dpi=130); plt.close()

    # monthly-style returns heatmap (21-bar blocks) for best Sharpe strategy
    best = max(results, key=lambda n: results[n][0]["sharpe"])
    eq = results[best][1]
    block = 21
    rets = [eq[i + block] / eq[i] - 1 for i in range(0, len(eq) - block, block)]
    cols = 12
    rows = int(np.ceil(len(rets) / cols))
    grid = np.full((rows, cols), np.nan)
    grid.flat[:len(rets)] = np.array(rets) * 100
    plt.figure(figsize=(11, 4.5))
    im = plt.imshow(grid, cmap="RdYlGn", aspect="auto",
                    vmin=-np.nanmax(np.abs(grid)), vmax=np.nanmax(np.abs(grid)))
    plt.colorbar(im, label="Return (%)")
    plt.title(f"Block Returns Heatmap (21-bar blocks) — {best} (synthetic data)")
    plt.xlabel("Block in year"); plt.ylabel("Year")
    for i in range(rows):
        for j in range(cols):
            if not np.isnan(grid[i, j]):
                plt.text(j, i, f"{grid[i, j]:.1f}", ha="center", va="center", fontsize=7)
    plt.tight_layout()
    plt.savefig(f"{IMG}/returns_heatmap.png", dpi=130); plt.close()
    print(f"\nBest Sharpe: {best}. Charts saved to docs/images/")


if __name__ == "__main__":
    main()
