import os
from typing import Optional

import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt
from matplotlib.figure import Figure

import config
import logging

logger = logging.getLogger(__name__)

# Plot configuration constants
PLOT_DPI = 300
BBOX_INCHES = "tight"
PROFIT_COLUMN = "profit_bps"
SYMBOL_COLUMN = "symbol"
TIMESTAMP_COLUMN = "timestamp"
LIQUIDITY_COLUMN = "available_liquidity_usd"
BUY_EXCHANGE_COLUMN = "buy_exchange"
SELL_EXCHANGE_COLUMN = "sell_exchange"

# Figure size constants
SMALL_FIGURE_SIZE = (10, 8)
MEDIUM_FIGURE_SIZE = (12, 6)
LARGE_FIGURE_SIZE = (14, 8)
WIDE_FIGURE_SIZE = (14, 6)

# Plot-specific constants
HISTOGRAM_BINS = 50
HISTOGRAM_ALPHA = 0.5
SCATTER_ALPHA = 0.5
SCATTER_SIZE = 30
LINE_ALPHA = 0.6
LINE_MARKER_SIZE = 2


def _configure_plot_style() -> None:
    """Configure seaborn plot style."""
    sns.set_style("whitegrid")


def _save_and_close_plot(filename: str) -> None:
    """Save plot to file and close it."""
    filepath = os.path.join(config.PLOTS_DIR, filename)
    plt.savefig(filepath, dpi=PLOT_DPI, bbox_inches=BBOX_INCHES)
    plt.close()


def _get_unique_symbols(opportunities: pd.DataFrame) -> list:
    """Extract unique symbols from opportunities dataframe."""
    return opportunities[SYMBOL_COLUMN].unique()


def _filter_by_symbol(opportunities: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Filter opportunities by symbol."""
    return opportunities[opportunities[SYMBOL_COLUMN] == symbol]


def _create_profit_distribution_plot(opportunities: pd.DataFrame) -> None:
    """Create histogram showing profit distribution by symbol."""
    plt.figure(figsize=MEDIUM_FIGURE_SIZE)

    for symbol in _get_unique_symbols(opportunities):
        symbol_opps = _filter_by_symbol(opportunities, symbol)
        plt.hist(
            symbol_opps[PROFIT_COLUMN],
            bins=HISTOGRAM_BINS,
            alpha=HISTOGRAM_ALPHA,
            label=symbol
        )

    plt.xlabel("Profit (basis points)")
    plt.ylabel("Frequency")
    plt.title("Distribution of Arbitrage Profits by Symbol")
    plt.legend()

    _save_and_close_plot("profit_distribution.png")


def _create_exchange_pairs_plot(opportunities: pd.DataFrame) -> None:
    """Create bar chart showing opportunities by exchange pair."""
    plt.figure(figsize=LARGE_FIGURE_SIZE)

    exchange_pairs = opportunities.groupby(
        [BUY_EXCHANGE_COLUMN, SELL_EXCHANGE_COLUMN]
    ).size()
    exchange_pairs.plot(kind="bar")

    plt.xlabel("Exchange Pair (Buy -> Sell)")
    plt.ylabel("Number of Opportunities")
    plt.title("Arbitrage Opportunities by Exchange Pair")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()

    _save_and_close_plot("opportunities_by_pair.png")


def _create_profit_over_time_plot(opportunities: pd.DataFrame) -> None:
    """Create line chart showing profit trends over time."""
    plt.figure(figsize=WIDE_FIGURE_SIZE)

    for symbol in _get_unique_symbols(opportunities):
        symbol_opps = _filter_by_symbol(opportunities, symbol).sort_values(TIMESTAMP_COLUMN)
        plt.plot(
            symbol_opps[TIMESTAMP_COLUMN],
            symbol_opps[PROFIT_COLUMN],
            alpha=LINE_ALPHA,
            marker="o",
            markersize=LINE_MARKER_SIZE,
            label=symbol
        )

    plt.xlabel("Time")
    plt.ylabel("Profit (basis points)")
    plt.title("Arbitrage Profit Over Time")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()

    _save_and_close_plot("profit_over_time.png")


def _create_liquidity_vs_profit_plot(opportunities: pd.DataFrame) -> None:
    """Create scatter plot showing relationship between liquidity and profit."""
    plt.figure(figsize=SMALL_FIGURE_SIZE)

    for symbol in _get_unique_symbols(opportunities):
        symbol_opps = _filter_by_symbol(opportunities, symbol)
        plt.scatter(
            symbol_opps[LIQUIDITY_COLUMN],
            symbol_opps[PROFIT_COLUMN],
            alpha=SCATTER_ALPHA,
            label=symbol,
            s=SCATTER_SIZE
        )

    plt.xlabel("Available Liquidity (USD)")
    plt.ylabel("Profit (basis points)")
    plt.title("Arbitrage Profit vs Available Liquidity")
    plt.xscale("log")
    plt.legend()
    plt.tight_layout()

    _save_and_close_plot("liquidity_vs_profit.png")


def create_visualizations(arbitrage_results: dict) -> None:
    """Create visualization plots for arbitrage opportunities."""
    logger.info("\nCreating visualizations...")

    opportunities = arbitrage_results.get("combined_opportunities")
    if opportunities is None:
        logger.info("No opportunities to visualize. skipping visualization.")
        return

    os.makedirs(config.PLOTS_DIR, exist_ok=True)
    _configure_plot_style()

    _create_profit_distribution_plot(opportunities)
    _create_exchange_pairs_plot(opportunities)
    _create_profit_over_time_plot(opportunities)
    _create_liquidity_vs_profit_plot(opportunities)

    logger.info(f"Saved visualizations to {config.PLOTS_DIR}")
