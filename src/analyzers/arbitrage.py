"""
Arbitrage opportunity detection and analysis
"""

import logging
from pathlib import Path
from typing import Optional

import pandas as pd

from config import FEES, LATENCY, EXECUTION_OVERHEAD_MS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants
DEFAULT_MIN_PROFIT_BPS = 10
DEFAULT_MIN_LIQUIDITY_USD = 10000
FORWARD_FILL_LIMIT_ROWS = 10
SAFE_POSITION_MULTIPLIER = 0.5
MAX_SAFE_POSITION_SIZE = 10
BASIS_POINTS_MULTIPLIER = 10000
PERCENTAGE_MULTIPLIER = 100
RESULTS_DIR = Path("results/opportunities")


class ArbitrageDetector:
    """
    Detects and analyzes arbitrage opportunities across exchanges.
    """

    def __init__(
        self,
        min_profit_bps: float = DEFAULT_MIN_PROFIT_BPS,
        min_liquidity_usd: float = DEFAULT_MIN_LIQUIDITY_USD,
    ):
        """
        Args:
            min_profit_bps: Minimum profit in basis points (0.01% = 1 bps)
            min_liquidity_usd: Minimum liquidity in USD to consider
        """
        self.min_profit_bps = min_profit_bps
        self.min_liquidity_usd = min_liquidity_usd

    def detect_opportunities(
        self, market_data: dict[str, pd.DataFrame], symbol: str
    ) -> pd.DataFrame:
        if not self._has_sufficient_exchanges(market_data):
            return pd.DataFrame()

        opportunities = self._find_all_opportunities(market_data, symbol)

        if not opportunities:
            return pd.DataFrame()

        df = self._process_opportunities(opportunities, symbol)
        return df

    def calculate_optimal_fees(self, opportunities: pd.DataFrame) -> pd.DataFrame:
        """
        For each exchange pair, calculate what fee levels would allow profitable arbitrage.
        """
        if opportunities.empty:
            return pd.DataFrame()

        results = []
        for (buy_ex, sell_ex), group in opportunities.groupby(
            ["buy_exchange", "sell_exchange"]
        ):
            fee_analysis = self._analyze_fee_structure(group, buy_ex, sell_ex)
            results.append(fee_analysis)

        return pd.DataFrame(results)

    @staticmethod
    def _has_sufficient_exchanges(market_data: dict[str, pd.DataFrame]) -> bool:
        """Check if we have enough exchanges for arbitrage detection."""
        exchange_count = len(market_data)
        if exchange_count < 2:
            logger.warning(f"Need at least 2 exchanges, got {exchange_count}")
            return False

        return True

    def _find_all_opportunities(
        self, market_data: dict[str, pd.DataFrame], symbol: str
    ) -> list[dict]:
        """Find all arbitrage opportunities across exchange pairs."""
        opportunities = []
        exchanges = list(market_data.keys())

        for i, exchange_a in enumerate(exchanges):
            for exchange_b in exchanges[i + 1 :]:
                merged_data = self._merge_market_data(
                    {
                        exchange_a: market_data[exchange_a],
                        exchange_b: market_data[exchange_b],
                    }
                )

                # Check both directions
                opportunities.extend(
                    self._check_pair(merged_data, exchange_a, exchange_b, symbol)
                )
                opportunities.extend(
                    self._check_pair(merged_data, exchange_b, exchange_a, symbol)
                )

        return opportunities

    def _process_opportunities(
        self, opportunities: list[dict], symbol: str
    ) -> pd.DataFrame:
        """Process raw opportunities into enriched DataFrame."""
        df = pd.DataFrame(opportunities)
        df = self._enrich_opportunities(df)
        df = self._filter_by_profit(df)

        logger.info(f"Detected {len(df)} arbitrage opportunities for {symbol}")

        if not df.empty:
            df = self._deduplicate_opportunities(df)

        return df

    def _filter_by_profit(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter opportunities by minimum profit threshold."""
        return df[df["profit_bps"] >= self.min_profit_bps]

    @staticmethod
    def _deduplicate_opportunities(df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate opportunities."""
        return df.drop_duplicates(
            subset=[
                "symbol",
                "buy_exchange",
                "sell_exchange",
                "buy_price",
                "sell_price",
            ],
            keep="first",
        )

    def _merge_market_data(self, market_data: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Merge market data from multiple exchanges on timestamp.
        """
        merged = None

        for exchange, df in market_data.items():
            if df.empty:
                continue

            df_prepared = self._prepare_exchange_data(df, exchange)
            merged = self._join_exchange_data(merged, df_prepared)

        if merged is None:
            return pd.DataFrame()

        return merged.ffill().dropna().reset_index()

    @staticmethod
    def _prepare_exchange_data(df: pd.DataFrame, exchange: str) -> pd.DataFrame:
        """Prepare exchange data with proper indexing and column naming."""
        df = df.copy().set_index("timestamp")
        return df.rename(
            columns={
                "best_bid": f"{exchange}_best_bid",
                "best_ask": f"{exchange}_best_ask",
                "best_bid_size": f"{exchange}_best_bid_size",
                "best_ask_size": f"{exchange}_best_ask_size",
            }
        )

    @staticmethod
    def _join_exchange_data(
        merged: Optional[pd.DataFrame], new_data: pd.DataFrame
    ) -> pd.DataFrame:
        """Join new exchange data to existing merged data."""
        if merged is None:
            return new_data
        return merged.join(new_data, how="outer")

    def _check_pair(
        self,
        merged_data: pd.DataFrame,
        buy_exchange: str,
        sell_exchange: str,
        symbol: str,
    ) -> list[dict]:
        """
        Check for arbitrage opportunities between a pair of exchanges.
        Buy on buy_exchange, sell on sell_exchange.
        """
        df = self._extract_pair_data(merged_data, buy_exchange, sell_exchange)

        if df.empty:
            return []

        fee_info = self._calculate_fees_and_latency(buy_exchange, sell_exchange)
        df = self._calculate_profitability(df, fee_info["total_fee_rate"])
        df = self._filter_profitable(df)

        if df.empty:
            return []

        df = self._calculate_position_sizes(df)
        df = self._filter_by_liquidity(df)

        if df.empty:
            return []

        df = self._calculate_safe_positions(df)

        return self._build_opportunities_list(
            df, symbol, buy_exchange, sell_exchange, fee_info
        )

    def _extract_pair_data(
        self, merged_data: pd.DataFrame, buy_exchange: str, sell_exchange: str
    ) -> pd.DataFrame:
        """Extract relevant columns for exchange pair."""
        column_mapping = self._get_column_mapping(buy_exchange, sell_exchange)
        columns = ["timestamp"] + list(column_mapping.keys())

        df = merged_data[columns].copy()
        df.columns = ["timestamp"] + list(column_mapping.values())

        return df

    @staticmethod
    def _get_column_mapping(buy_exchange: str, sell_exchange: str) -> dict[str, str]:
        """Get column name mapping for exchange pair."""
        return {
            f"{buy_exchange}_best_ask": "buy_price",
            f"{sell_exchange}_best_bid": "sell_price",
            f"{buy_exchange}_best_ask_size": "buy_size",
            f"{sell_exchange}_best_bid_size": "sell_size",
        }

    def _calculate_fees_and_latency(
        self, buy_exchange: str, sell_exchange: str
    ) -> dict[str, float]:
        """Calculate total fees and latency for exchange pair."""
        buy_fee = self.calculate_total_fees(buy_exchange, is_maker=False)
        sell_fee = self.calculate_total_fees(sell_exchange, is_maker=False)
        latency_ms = self.calculate_latency(buy_exchange, sell_exchange)

        return {"total_fee_rate": buy_fee + sell_fee, "latency_ms": latency_ms}

    @staticmethod
    def _calculate_profitability(
        df: pd.DataFrame, total_fee_rate: float
    ) -> pd.DataFrame:
        """Calculate gross and net profit rates."""
        df["gross_profit_rate"] = (
            (df["sell_price"] - df["buy_price"])
            / df["buy_price"]
            * PERCENTAGE_MULTIPLIER
        )
        df["net_profit_rate"] = df["gross_profit_rate"] - total_fee_rate
        return df

    @staticmethod
    def _filter_profitable(df: pd.DataFrame) -> pd.DataFrame:
        """Filter for positive net profit."""
        return df[df["net_profit_rate"] > 0].copy()

    @staticmethod
    def _calculate_position_sizes(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate maximum position sizes based on available liquidity."""
        df["max_size"] = df[["buy_size", "sell_size"]].min(axis=1)
        df["position_usd"] = df["max_size"] * df["buy_price"]
        return df

    def _filter_by_liquidity(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter opportunities by minimum liquidity requirement."""
        return df[df["position_usd"] >= self.min_liquidity_usd].copy()

    @staticmethod
    def _calculate_safe_positions(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate safe position sizes and profits."""
        df["safe_position_size"] = df["max_size"].apply(
            lambda x: min(x * SAFE_POSITION_MULTIPLIER, MAX_SAFE_POSITION_SIZE)
        )
        df["safe_position_usd"] = df["safe_position_size"] * df["buy_price"]
        df["potential_profit_usd"] = (
            df["safe_position_usd"] * df["net_profit_rate"] / PERCENTAGE_MULTIPLIER
        )
        return df

    def _build_opportunities_list(
        self,
        df: pd.DataFrame,
        symbol: str,
        buy_exchange: str,
        sell_exchange: str,
        fee_info: dict[str, float],
    ) -> list[dict]:
        """Build list of opportunity dictionaries from DataFrame."""
        opportunities = []

        for _, row in df.iterrows():
            opportunity = self._create_opportunity_dict(
                row, symbol, buy_exchange, sell_exchange, fee_info
            )
            opportunities.append(opportunity)

        return opportunities

    @staticmethod
    def _create_opportunity_dict(
        row: pd.Series,
        symbol: str,
        buy_exchange: str,
        sell_exchange: str,
        fee_info: dict[str, float],
    ) -> dict:
        """Create opportunity dictionary from row data."""
        return {
            "timestamp": row["timestamp"],
            "symbol": symbol,
            "buy_exchange": buy_exchange,
            "sell_exchange": sell_exchange,
            "buy_price": row["buy_price"],
            "sell_price": row["sell_price"],
            "gross_profit_rate": row["gross_profit_rate"],
            "net_profit_rate": row["net_profit_rate"],
            "profit_bps": row["net_profit_rate"] * PERCENTAGE_MULTIPLIER,
            "fees_bps": fee_info["total_fee_rate"] * PERCENTAGE_MULTIPLIER,
            "latency_ms": fee_info["latency_ms"],
            "available_liquidity_usd": row["position_usd"],
            "safe_position_size": row["safe_position_size"],
            "safe_position_usd": row["safe_position_usd"],
            "potential_profit_usd": row["potential_profit_usd"],
        }

    # Private methods - Enrichment

    def _enrich_opportunities(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add additional metrics to opportunities DataFrame."""
        if df.empty:
            return df

        df = self._calculate_spread_metrics(df)
        df = df.sort_values("profit_bps", ascending=False)

        return df

    @staticmethod
    def _calculate_spread_metrics(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate spread-related metrics."""
        df["spread_bps"] = (
            (df["sell_price"] - df["buy_price"]) / df["buy_price"]
        ) * BASIS_POINTS_MULTIPLIER
        df["breakeven_fee_bps"] = df["spread_bps"]
        return df

    def _analyze_fee_structure(
        self, group: pd.DataFrame, buy_exchange: str, sell_exchange: str
    ) -> dict:
        """Analyze fee structure for an exchange pair."""
        spread_stats = self._calculate_spread_statistics(group)
        current_fees_bps = group["fees_bps"].iloc[0] if len(group) > 0 else 0

        return {
            "buy_exchange": buy_exchange,
            "sell_exchange": sell_exchange,
            "num_opportunities": len(group),
            "current_fees_bps": current_fees_bps,
            "max_sustainable_fees_bps": spread_stats["median_gross_spread_bps"],
            "fees_currently_profitable": current_fees_bps
            < spread_stats["median_gross_spread_bps"],
            **spread_stats,
        }

    @staticmethod
    def _calculate_spread_statistics(group: pd.DataFrame) -> dict[str, float]:
        """Calculate statistical measures of spread."""
        return {
            "avg_gross_spread_bps": group["spread_bps"].mean(),
            "median_gross_spread_bps": group["spread_bps"].median(),
            "p75_gross_spread_bps": group["spread_bps"].quantile(0.75),
            "p90_gross_spread_bps": group["spread_bps"].quantile(0.90),
        }

    @staticmethod
    def calculate_total_fees(exchange: str, is_maker: bool = False) -> float:
        """
        Calculate total trading fees for an exchange (in decimal, e.g., 0.001 = 0.1%)
        """
        fees = FEES.get(exchange, {"maker": 0.1, "taker": 0.2, "withdrawal": 0.001})

        trading_fee = fees["maker"] if is_maker else fees["taker"]
        withdrawal_fee = fees["withdrawal"]

        return trading_fee + withdrawal_fee

    @staticmethod
    def calculate_latency(exchange1: str, exchange2: str) -> float:
        """
        Get latency between two exchanges in milliseconds
        """
        key = tuple(sorted([exchange1, exchange2]))
        base_latency = LATENCY.get(key, LATENCY.get((key[1], key[0]), 150))

        return base_latency + EXECUTION_OVERHEAD_MS
