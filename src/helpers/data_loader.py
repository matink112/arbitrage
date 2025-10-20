"""
Data loader for Tardis.dev cryptocurrency market data
"""

import logging
from concurrent.futures import ThreadPoolExecutor, wait
from typing import Optional

import pandas as pd

import config
from config import SYMBOL_MAPPING
from src.services.tardis import TardisDataLoader

logger = logging.getLogger(__name__)


MAX_CONCURRENT_DOWNLOADS = 10


def download_data() -> None:
    """Download data from Tardis for all exchanges and symbols using concurrent threads."""
    loader = TardisDataLoader(config.DATA_DIR)

    def download_single(exchange: str, symbol: str) -> tuple:
        """Download data for a single exchange-symbol pair."""
        try:
            result = loader.download_data(exchange, symbol, config.ANALYSIS_DATE)
            if result:
                logger.info(f"Downloaded {exchange} {symbol}")
                return exchange, symbol, True
        except Exception as e:
            logger.error(f"Error downloading {exchange} {symbol}: {e}")

        return exchange, symbol, None

    logger.info("Downloading market data from Tardis.dev...")

    tasks = [
        (exchange, symbol)
        for exchange in config.EXCHANGES
        for symbol in config.SYMBOLS.get(exchange, [])
    ]

    with ThreadPoolExecutor(
        max_workers=min(MAX_CONCURRENT_DOWNLOADS, len(tasks))
    ) as executor:
        futures = [executor.submit(download_single, ex, sym) for ex, sym in tasks]
        wait(futures)

    logger.info("Data download complete")


def load_market_data_per_symbol(
    loader: TardisDataLoader, symbol: str
) -> dict[str, pd.DataFrame]:
    """Load market data for a single symbol across all exchanges."""
    exchange_data = {}

    for exchange in config.EXCHANGES:
        exchange_symbol = _find_exchange_symbol(exchange, symbol)
        if not exchange_symbol:
            continue

        df = loader.load_orderbook_data(exchange, exchange_symbol, config.ANALYSIS_DATE)

        if not df.empty:
            exchange_data[exchange] = df
            logger.info(f"Loaded {len(df)} records for {exchange} {exchange_symbol}")

    return exchange_data


def _find_exchange_symbol(exchange: str, symbol: str) -> Optional[str]:
    """Find exchange-specific symbol name."""
    return next(
        (
            exchange_symbol
            for exchange_symbol in config.SYMBOLS.get(exchange, [])
            if normalize_symbol(exchange_symbol) == symbol
        ),
        None,
    )


def normalize_symbol(symbol: str) -> str:
    """
    Normalize symbol names across exchanges to a common format
    """

    for base_symbol, variants in SYMBOL_MAPPING.items():
        if symbol in variants:
            return base_symbol

    # Fallback: basic normalization
    normalized = symbol.upper().replace("/", "").replace("-", "")
    for base in ["BTC", "ETH", "SOL"]:
        if base in normalized:
            return base

    return symbol
