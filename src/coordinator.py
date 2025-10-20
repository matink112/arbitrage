import logging
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Dict

import pandas as pd

import config
from src.analyzers.arbitrage import ArbitrageDetector
from src.helpers.data_loader import load_market_data_per_symbol
from src.services.tardis import TardisDataLoader
from src.analyzers.leadlag import LeadLagAnalyzer
from src.helpers.persist import save_results

logger = logging.getLogger(__name__)


def start_analyze() -> dict:
    """
    Analyze arbitrage opportunities across all symbols using multiprocessing
    """
    logger.info("Analyzing arbitrage opportunities...")

    opportunities_result = {"opportunities_by_symbol": {}, "summary_stats": {}}
    all_opportunities = []

    # Use ProcessPoolExecutor for CPU-bound analysis
    max_workers = min(len(config.SYMBOLS_TO_ANALYZE), os.cpu_count() or 4)

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_analyze_single_symbol, symbol): symbol
            for symbol in config.SYMBOLS_TO_ANALYZE
        }

        for future in as_completed(futures):
            symbol, opportunities, stats, lead_lag_results = future.result()

            if opportunities is not None:
                opportunities_result["opportunities_by_symbol"][symbol] = opportunities
                all_opportunities.append(opportunities)
                opportunities_result["summary_stats"][symbol] = stats

    # Combine all opportunities
    if all_opportunities:
        opportunities_result["combined_opportunities"] = pd.concat(
            all_opportunities, ignore_index=True
        )

    return opportunities_result


def _analyze_single_symbol(symbol: str) -> tuple:
    """
    Analyze arbitrage for a single symbol (designed for multiprocessing)
    """

    logger.info("Start Arbitrage Analysis for %s", symbol)
    data_loader = TardisDataLoader(config.DATA_DIR)

    exchange_data = load_market_data_per_symbol(data_loader, symbol)

    arbitrage_opportunities, arbitrage_stats = _single_symbol_arbitrage_analyzer(
        symbol, exchange_data
    )
    lead_lag_results = _single_symbol_analyze_lead_lag(symbol, exchange_data)

    save_results(symbol, arbitrage_opportunities, arbitrage_stats, lead_lag_results)

    return symbol, arbitrage_opportunities, arbitrage_stats, lead_lag_results


def _single_symbol_arbitrage_analyzer(symbol, exchange_data):
    detector = ArbitrageDetector(
        min_profit_bps=config.MIN_PROFIT_THRESHOLD_PCT * 100,
        min_liquidity_usd=config.MIN_LIQUIDITY_USD,
    )

    logger.info("Start detecting opportunities for %s", symbol)
    opportunities = detector.detect_opportunities(exchange_data, symbol)

    if not opportunities.empty:
        stats = calculate_statistics(opportunities)
        fee_analysis = detector.calculate_optimal_fees(opportunities)

        stats["fee_analysis"] = fee_analysis.to_dict("records")

        logger.info(f"Found {len(opportunities)} opportunities for {symbol}")
        logger.info(f"Average profit: {stats['avg_profit_bps']:.2f} bps")

        return opportunities, stats
    else:
        logger.info(f"No arbitrage opportunities found for {symbol}")
        return None, None


def _single_symbol_analyze_lead_lag(symbol: str, exchange_data) -> Dict:
    """
    Analyze lead-lag relationships between exchanges
    """
    logger.info("\nAnalyzing lead-lag relationships...")

    analyzer = LeadLagAnalyzer(max_lag_ms=5000)

    logger.info(f"\nAnalyzing lead-lag for {symbol}...")

    # Lead-lag analysis
    lead_lag = analyzer.analyze(exchange_data, symbol)

    results = {
        "lead_lag": lead_lag,
    }

    # Log results
    if lead_lag.get("price_leadership", {}).get("primary_leader"):
        leader = lead_lag["price_leadership"]["primary_leader"]
        logger.info(f"Primary price leader for {symbol}: {leader}")

    if lead_lag.get("lead_lag_summary"):
        logger.info(f"Lead-lag summary for {symbol}:")
        for item in lead_lag["lead_lag_summary"]:
            logger.info(
                f"  {item['leader']} leads with {item['lag_ms']:.1f}ms lag "
                f"(correlation: {item['correlation']:.3f})"
            )

    return results


def calculate_statistics(opportunities: pd.DataFrame) -> Dict:
    """
    Calculate summary statistics from detected opportunities
    """
    if opportunities.empty:
        return {
            "total_opportunities": 0,
            "avg_profit_bps": 0,
            "max_profit_bps": 0,
            "avg_duration_ms": 0,
            "total_potential_profit_usd": 0,
        }

    stats = {
        "total_opportunities": len(opportunities),
        "avg_profit_bps": opportunities["profit_bps"].mean(),
        "max_profit_bps": opportunities["profit_bps"].max(),
        "avg_duration_ms": opportunities["duration_ms"].mean()
        if "duration_ms" in opportunities.columns
        else 0,
        "total_potential_profit_usd": opportunities["potential_profit_usd"].sum()
        if "potential_profit_usd" in opportunities.columns
        else 0,
        "by_exchange_pair": {},
    }

    # Group by exchange pair
    if (
        "buy_exchange" in opportunities.columns
        and "sell_exchange" in opportunities.columns
    ):
        for (buy_ex, sell_ex), group in opportunities.groupby(
            ["buy_exchange", "sell_exchange"]
        ):
            stats["by_exchange_pair"][f"{buy_ex}->{sell_ex}"] = {
                "count": len(group),
                "avg_profit_bps": group["profit_bps"].mean(),
                "total_potential_profit_usd": group["potential_profit_usd"].sum()
                if "potential_profit_usd" in group.columns
                else 0,
            }

    return stats
