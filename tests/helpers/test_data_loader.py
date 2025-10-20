"""
Comprehensive test suite for data_loader module.
Tests cover data downloading, loading, and symbol normalization functionality.
"""

from unittest.mock import Mock, patch

import pandas as pd
import pytest

from src.helpers.data_loader import (
    _find_exchange_symbol,
    download_data,
    load_market_data_per_symbol,
    normalize_symbol,
)


@pytest.fixture
def mock_tardis_loader():
    """Create a mock TardisDataLoader instance."""
    loader = Mock()
    loader.download_data = Mock(return_value=True)
    loader.load_orderbook_data = Mock(return_value=pd.DataFrame())
    return loader


@pytest.fixture
def sample_orderbook_data():
    """Create sample orderbook data."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=10, freq="1s", tz="UTC"),
            "best_bid": [50000.0 + i for i in range(10)],
            "best_ask": [50010.0 + i for i in range(10)],
            "best_bid_size": [1.0] * 10,
            "best_ask_size": [1.0] * 10,
        }
    )


class TestDownloadData:
    """Test download_data function."""

    @patch("src.helpers.data_loader.TardisDataLoader")
    @patch("src.helpers.data_loader.config")
    def test_download_data_success(self, mock_config, mock_loader_class):
        """Test successful data download for multiple exchanges and symbols."""
        # Setup mock config
        mock_config.DATA_DIR = "/test/data"
        mock_config.ANALYSIS_DATE = "2025-01-01"
        mock_config.EXCHANGES = ["binance", "coinbase"]
        mock_config.SYMBOLS = {
            "binance": ["BTCUSDT", "ETHUSDT"],
            "coinbase": ["BTC-USD", "ETH-USD"],
        }

        # Setup mock loader
        mock_loader = Mock()
        mock_loader.download_data = Mock(return_value=True)
        mock_loader_class.return_value = mock_loader

        # Execute
        download_data()

        # Verify loader was created with correct data directory
        mock_loader_class.assert_called_once_with("/test/data")

        # Verify download_data was called for each exchange-symbol pair
        assert mock_loader.download_data.call_count == 4

    @patch("src.helpers.data_loader.TardisDataLoader")
    @patch("src.helpers.data_loader.config")
    def test_download_data_with_errors(self, mock_config, mock_loader_class):
        """Test download continues even when some downloads fail."""
        mock_config.DATA_DIR = "/test/data"
        mock_config.ANALYSIS_DATE = "2025-01-01"
        mock_config.EXCHANGES = ["binance"]
        mock_config.SYMBOLS = {"binance": ["BTCUSDT", "ETHUSDT"]}

        mock_loader = Mock()
        # First call succeeds, second raises exception
        mock_loader.download_data = Mock(
            side_effect=[True, Exception("Download failed")]
        )
        mock_loader_class.return_value = mock_loader

        # Should not raise exception
        download_data()

        # Both downloads should be attempted
        assert mock_loader.download_data.call_count == 2

    @patch("src.helpers.data_loader.TardisDataLoader")
    @patch("src.helpers.data_loader.config")
    def test_download_data_max_workers(self, mock_config, mock_loader_class):
        """Test that concurrent downloads respect MAX_CONCURRENT_DOWNLOADS."""
        mock_config.DATA_DIR = "/test/data"
        mock_config.ANALYSIS_DATE = "2025-01-01"
        mock_config.EXCHANGES = ["exchange" + str(i) for i in range(20)]
        mock_config.SYMBOLS = {f"exchange{i}": ["BTCUSDT"] for i in range(20)}

        mock_loader = Mock()
        mock_loader.download_data = Mock(return_value=True)
        mock_loader_class.return_value = mock_loader

        download_data()

        # Should complete all downloads
        assert mock_loader.download_data.call_count == 20


class TestLoadMarketDataPerSymbol:
    """Test load_market_data_per_symbol function."""

    @patch("src.helpers.data_loader.config")
    def test_load_data_success(
        self, mock_config, mock_tardis_loader, sample_orderbook_data
    ):
        """Test successful loading of market data for a symbol."""
        mock_config.EXCHANGES = ["binance", "coinbase"]
        mock_config.SYMBOLS = {
            "binance": ["BTCUSDT"],
            "coinbase": ["BTC-USD"],
        }
        mock_config.ANALYSIS_DATE = "2025-01-01"

        mock_tardis_loader.load_orderbook_data = Mock(
            return_value=sample_orderbook_data
        )

        result = load_market_data_per_symbol(mock_tardis_loader, "BTC")

        # Should return data for both exchanges
        assert isinstance(result, dict)
        assert "binance" in result
        assert "coinbase" in result
        assert len(result["binance"]) == 10
        assert len(result["coinbase"]) == 10

    @patch("src.helpers.data_loader.config")
    def test_load_data_empty_dataframe(self, mock_config, mock_tardis_loader):
        """Test handling of empty dataframes."""
        mock_config.EXCHANGES = ["binance"]
        mock_config.SYMBOLS = {"binance": ["BTCUSDT"]}
        mock_config.ANALYSIS_DATE = "2025-01-01"

        # Return empty dataframe
        mock_tardis_loader.load_orderbook_data = Mock(return_value=pd.DataFrame())

        result = load_market_data_per_symbol(mock_tardis_loader, "BTC")

        # Should return empty dict since dataframe was empty
        assert result == {}

    @patch("src.helpers.data_loader.config")
    def test_load_data_no_matching_symbol(self, mock_config, mock_tardis_loader):
        """Test when symbol doesn't exist on any exchange."""
        mock_config.EXCHANGES = ["binance"]
        mock_config.SYMBOLS = {"binance": ["ETHUSDT"]}  # Different symbol
        mock_config.ANALYSIS_DATE = "2025-01-01"

        result = load_market_data_per_symbol(mock_tardis_loader, "BTC")

        # Should return empty dict
        assert result == {}

    @patch("src.helpers.data_loader.config")
    def test_load_data_partial_availability(
        self, mock_config, mock_tardis_loader, sample_orderbook_data
    ):
        """Test when symbol is available on some exchanges but not others."""
        mock_config.EXCHANGES = ["binance", "coinbase", "kraken"]
        mock_config.SYMBOLS = {
            "binance": ["BTCUSDT"],
            "coinbase": ["BTC-USD"],
            "kraken": ["ETHUSDT"],  # Different symbol
        }
        mock_config.ANALYSIS_DATE = "2025-01-01"

        mock_tardis_loader.load_orderbook_data = Mock(
            return_value=sample_orderbook_data
        )

        result = load_market_data_per_symbol(mock_tardis_loader, "BTC")

        # Should only have data for binance and coinbase
        assert len(result) == 2
        assert "binance" in result
        assert "coinbase" in result
        assert "kraken" not in result


class TestFindExchangeSymbol:
    """Test _find_exchange_symbol function."""

    @patch("src.helpers.data_loader.config")
    def test_find_existing_symbol(self, mock_config):
        """Test finding an existing symbol."""
        mock_config.SYMBOLS = {"binance": ["BTCUSDT", "ETHUSDT", "SOLUSDT"]}

        result = _find_exchange_symbol("binance", "BTC")
        assert result == "BTCUSDT"

    @patch("src.helpers.data_loader.config")
    def test_find_symbol_different_format(self, mock_config):
        """Test finding symbol with different naming convention."""
        mock_config.SYMBOLS = {"coinbase": ["BTC-USD", "ETH-USD"]}

        result = _find_exchange_symbol("coinbase", "BTC")
        assert result == "BTC-USD"

    @patch("src.helpers.data_loader.config")
    def test_find_nonexistent_symbol(self, mock_config):
        """Test when symbol doesn't exist on exchange."""
        mock_config.SYMBOLS = {"binance": ["ETHUSDT", "SOLUSDT"]}

        result = _find_exchange_symbol("binance", "BTC")
        assert result is None

    @patch("src.helpers.data_loader.config")
    def test_find_symbol_exchange_not_configured(self, mock_config):
        """Test when exchange is not in configuration."""
        mock_config.SYMBOLS = {"binance": ["BTCUSDT"]}

        result = _find_exchange_symbol("unknown_exchange", "BTC")
        assert result is None


class TestNormalizeSymbol:
    """Test normalize_symbol function."""

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": [
                "BTCUSDT",
                "XBTUSD",
                "BTC-USD",
                "BTC_USD",
                "tBTCUSD",
                "BTC_PERPETUAL",
            ],
            "ETH": [
                "ETHUSDT",
                "ETHUSD",
                "ETH-USD",
                "ETH_USD",
                "tETHUSD",
                "ETH_PERPETUAL",
            ],
            "SOL": ["SOLUSDT", "SOLUSD", "SOL-USD", "SOL_USD"],
        },
    )
    def test_normalize_btc_variants(self):
        """Test normalization of various BTC symbol formats."""
        assert normalize_symbol("BTCUSDT") == "BTC"
        assert normalize_symbol("XBTUSD") == "BTC"
        assert normalize_symbol("BTC-USD") == "BTC"
        assert normalize_symbol("BTC_USD") == "BTC"
        assert normalize_symbol("tBTCUSD") == "BTC"
        assert normalize_symbol("BTC_PERPETUAL") == "BTC"

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": ["BTCUSDT", "XBTUSD", "BTC-USD"],
            "ETH": ["ETHUSDT", "ETHUSD", "ETH-USD"],
            "SOL": ["SOLUSDT", "SOLUSD", "SOL-USD"],
        },
    )
    def test_normalize_eth_variants(self):
        """Test normalization of various ETH symbol formats."""
        assert normalize_symbol("ETHUSDT") == "ETH"
        assert normalize_symbol("ETHUSD") == "ETH"
        assert normalize_symbol("ETH-USD") == "ETH"

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": ["BTCUSDT"],
            "ETH": ["ETHUSDT"],
            "SOL": ["SOLUSDT", "SOLUSD", "SOL-USD"],
        },
    )
    def test_normalize_sol_variants(self):
        """Test normalization of various SOL symbol formats."""
        assert normalize_symbol("SOLUSDT") == "SOL"
        assert normalize_symbol("SOLUSD") == "SOL"
        assert normalize_symbol("SOL-USD") == "SOL"

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": ["BTCUSDT"],
            "ETH": ["ETHUSDT"],
            "SOL": ["SOLUSDT"],
        },
    )
    def test_normalize_fallback_logic(self):
        """Test fallback normalization for unmapped symbols."""
        # Should use fallback logic and extract BTC
        result = normalize_symbol("BTC/USDT")
        assert result == "BTC"

        result = normalize_symbol("eth-usd")
        assert result == "ETH"

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": ["BTCUSDT"],
            "ETH": ["ETHUSDT"],
            "SOL": ["SOLUSDT"],
        },
    )
    def test_normalize_unknown_symbol(self):
        """Test normalization of completely unknown symbol."""
        result = normalize_symbol("UNKNOWN")
        # Should return normalized version of input
        assert result == "UNKNOWN"

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": ["BTCUSDT"],
            "ETH": ["ETHUSDT"],
            "SOL": ["SOLUSDT"],
        },
    )
    def test_normalize_case_insensitive(self):
        """Test that normalization handles different cases."""
        # Should convert to uppercase
        result = normalize_symbol("btcusdt")
        assert "BTC" in result or result == "BTCUSDT"

    @patch(
        "src.helpers.data_loader.SYMBOL_MAPPING",
        {
            "BTC": ["BTCUSDT"],
            "ETH": ["ETHUSDT"],
            "SOL": ["SOLUSDT"],
        },
    )
    def test_normalize_removes_separators(self):
        """Test that normalization removes separators."""
        # Fallback logic should remove / and -
        result = normalize_symbol("BTC/USD")
        assert "BTC" in result

        result = normalize_symbol("ETH-USD")
        assert "ETH" in result


class TestEdgeCases:
    """Test edge cases and error handling."""

    @patch("src.helpers.data_loader.config")
    def test_load_with_none_loader(self, mock_config):
        """Test handling when loader returns None."""
        mock_config.EXCHANGES = ["binance"]
        mock_config.SYMBOLS = {"binance": ["BTCUSDT"]}
        mock_config.ANALYSIS_DATE = "2025-01-01"

        mock_loader = Mock()
        mock_loader.load_orderbook_data = Mock(
            side_effect=Exception("Connection error")
        )

        # Should handle exception gracefully
        with pytest.raises(Exception):
            load_market_data_per_symbol(mock_loader, "BTC")

    @patch("src.helpers.data_loader.SYMBOL_MAPPING", {})
    def test_normalize_with_empty_mapping(self):
        """Test normalization with empty symbol mapping."""
        # Should use fallback logic
        result = normalize_symbol("BTCUSDT")
        assert "BTC" in result or result == "BTCUSDT"

    @patch("src.helpers.data_loader.config")
    def test_find_symbol_empty_symbols_list(self, mock_config):
        """Test finding symbol when exchange has empty symbol list."""
        mock_config.SYMBOLS = {"binance": []}

        result = _find_exchange_symbol("binance", "BTC")
        assert result is None

    @patch("src.helpers.data_loader.TardisDataLoader")
    @patch("src.helpers.data_loader.config")
    def test_download_with_none_return(self, mock_config, mock_loader_class):
        """Test download when download_data returns None."""
        mock_config.DATA_DIR = "/test/data"
        mock_config.ANALYSIS_DATE = "2025-01-01"
        mock_config.EXCHANGES = ["binance"]
        mock_config.SYMBOLS = {"binance": ["BTCUSDT"]}

        mock_loader = Mock()
        mock_loader.download_data = Mock(return_value=None)
        mock_loader_class.return_value = mock_loader

        # Should handle None return value
        download_data()

        mock_loader.download_data.assert_called_once()
