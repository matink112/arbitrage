import json
import logging
import os
from typing import Dict
import pandas as pd
import config

logger = logging.getLogger(__name__)

def _save_arbitrage_opportunities(symbol: str, opportunities: pd.DataFrame) -> None:
    if not opportunities.empty:
        opportunities.to_csv(
            os.path.join(config.RESULTS_DIR, f'{symbol}_arbitrage_opportunities.csv'), index=False
        )
        logger.info("Saved arbitrage opportunities.")


def _save_summary_statistics(symbol: str, stats: Dict) -> None:
    if stats:
        with open(os.path.join(config.RESULTS_DIR, f'{symbol}_summary_statistics.json'), 'w') as f:
            json.dump({k: v for k, v in stats.items()},f, indent=2, default=str)
        logger.info("Saved summary statistics.")

def _save_lead_lag_analysis(symbol: str, lead_lag_results: Dict) -> None:
    if lead_lag_results:
        with open(os.path.join(config.RESULTS_DIR, f'{symbol}_lead_lag_analysis.json'), 'w') as f:
            json.dump(lead_lag_results, f, indent=2, default=str)
        logger.info("Saved lead-lag analysis.")


def save_results(symbol: str, arbitrage_opportunities: pd.DataFrame, arbitrage_stats, lead_lag_results: Dict) -> None:
    """
    Save analysis results to files
    """
    logger.info("Saving results...")
    os.makedirs(config.RESULTS_DIR, exist_ok=True)

    _save_arbitrage_opportunities(symbol, arbitrage_opportunities)
    _save_summary_statistics(symbol, arbitrage_stats)
    _save_lead_lag_analysis(symbol, lead_lag_results)
