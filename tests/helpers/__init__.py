"""Helpers test package."""
"""
Pytest configuration and shared fixtures for the test suite.
"""

import pandas as pd
import pytest
from datetime import datetime, timezone


@pytest.fixture
def sample_timestamp():
    """Return a sample timestamp."""
    return pd.Timestamp("2025-01-01 00:00:00", tz="UTC")


@pytest.fixture
def sample_orderbook_data():
    """Create sample order book data for a single exchange."""
    timestamps = pd.date_range("2025-01-01", periods=5, freq="1s", tz="UTC")
    
    return pd.DataFrame({
        "timestamp": timestamps,
        "best_bid": [50000.0, 50001.0, 50002.0, 50003.0, 50004.0],
        "best_ask": [50001.0, 50002.0, 50003.0, 50004.0, 50005.0],
        "best_bid_size": [1.5, 1.6, 1.7, 1.8, 1.9],
        "best_ask_size": [1.4, 1.5, 1.6, 1.7, 1.8],
    })


@pytest.fixture
def sample_market_data(sample_orderbook_data):
    """Create sample market data for multiple exchanges."""
    data = {}
    
    # Exchange 1: binance - lower prices
    data["binance"] = sample_orderbook_data.copy()
    
    # Exchange 2: coinbase - higher prices (arbitrage opportunity)
    data["coinbase"] = sample_orderbook_data.copy()
    data["coinbase"]["best_bid"] = data["coinbase"]["best_bid"] + 100
    data["coinbase"]["best_ask"] = data["coinbase"]["best_ask"] + 100
    
    return data


@pytest.fixture
def sample_opportunities_df():
    """Create sample arbitrage opportunities DataFrame."""
    return pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=3, freq="1h", tz="UTC"),
        "symbol": ["BTC", "BTC", "ETH"],
        "buy_exchange": ["binance", "kraken", "binance"],
        "sell_exchange": ["coinbase", "coinbase", "coinbase"],
        "buy_price": [50000.0, 50100.0, 3000.0],
        "sell_price": [50200.0, 50300.0, 3020.0],
        "gross_profit_rate": [0.40, 0.40, 0.67],
        "net_profit_rate": [0.20, 0.20, 0.47],
        "profit_bps": [20.0, 20.0, 47.0],
        "fees_bps": [20.0, 20.0, 20.0],
        "latency_ms": [180.0, 50.0, 180.0],
        "available_liquidity_usd": [75000.0, 80000.0, 45000.0],
        "safe_position_size": [0.75, 0.80, 7.5],
        "safe_position_usd": [37500.0, 40000.0, 22500.0],
        "potential_profit_usd": [75.0, 80.0, 105.75],
    })


@pytest.fixture
def mock_config(monkeypatch):
    """Mock config values for testing."""
    import config
    
    monkeypatch.setattr(config, "EXCHANGES", ["binance", "coinbase", "kraken"])
    monkeypatch.setattr(config, "SYMBOLS_TO_ANALYZE", ["BTC", "ETH"])
    monkeypatch.setattr(config, "MIN_PROFIT_THRESHOLD_PCT", 0.001)
    monkeypatch.setattr(config, "MIN_LIQUIDITY_USD", 10000)
    monkeypatch.setattr(config, "DATA_DIR", "test_data")
    monkeypatch.setattr(config, "RESULTS_DIR", "test_results")
    monkeypatch.setattr(config, "PLOTS_DIR", "test_plots")
    
    return config

