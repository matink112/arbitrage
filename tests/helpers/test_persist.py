"""
Comprehensive test suite for persist module.
Tests cover saving arbitrage opportunities, statistics, and lead-lag analysis.
"""

import os
from unittest.mock import mock_open, patch

import pandas as pd
import pytest

from src.helpers.persist import (
    _save_arbitrage_opportunities,
    _save_lead_lag_analysis,
    _save_summary_statistics,
    save_results,
)


@pytest.fixture
def sample_opportunities_df():
    """Create sample arbitrage opportunities DataFrame."""
    return pd.DataFrame(
        {
            "timestamp": [pd.Timestamp("2025-01-01", tz="UTC")] * 3,
            "symbol": ["BTC", "BTC", "ETH"],
            "buy_exchange": ["binance", "binance", "kraken"],
            "sell_exchange": ["coinbase", "kraken", "coinbase"],
            "buy_price": [50000.0, 50000.0, 3000.0],
            "sell_price": [50100.0, 50050.0, 3010.0],
            "profit_bps": [10.0, 5.0, 23.0],
            "fees_bps": [10.0, 5.0, 10.0],
        }
    )


@pytest.fixture
def sample_statistics():
    """Create sample summary statistics."""
    return {
        "total_opportunities": 150,
        "avg_profit_bps": 15.5,
        "max_profit_bps": 45.2,
        "min_profit_bps": 2.1,
        "total_liquidity_usd": 1500000.0,
        "exchange_pairs": {
            "binance_coinbase": 50,
            "kraken_coinbase": 30,
        },
        "timestamp": pd.Timestamp("2025-01-01", tz="UTC"),
    }


@pytest.fixture
def sample_lead_lag_results():
    """Create sample lead-lag analysis results."""
    return {
        "binance_coinbase": {
            "correlation": 0.85,
            "lead_lag_seconds": 2.5,
            "leader": "binance",
        },
        "kraken_coinbase": {
            "correlation": 0.72,
            "lead_lag_seconds": 1.8,
            "leader": "kraken",
        },
    }


@pytest.fixture
def empty_opportunities_df():
    """Create empty opportunities DataFrame."""
    return pd.DataFrame()


class TestSaveArbitrageOpportunities:
    """Test _save_arbitrage_opportunities function."""

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv")
    def test_save_non_empty_opportunities(
        self, mock_to_csv, mock_config, sample_opportunities_df
    ):
        """Test saving non-empty arbitrage opportunities."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_arbitrage_opportunities("BTC", sample_opportunities_df)

        # Verify CSV was saved with correct filename
        expected_path = os.path.join("/test/results", "BTC_arbitrage_opportunities.csv")
        mock_to_csv.assert_called_once_with(expected_path, index=False)

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv")
    def test_save_empty_opportunities(
        self, mock_to_csv, mock_config, empty_opportunities_df
    ):
        """Test that empty opportunities are not saved."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_arbitrage_opportunities("BTC", empty_opportunities_df)

        # Should not save empty dataframe
        mock_to_csv.assert_not_called()

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv")
    def test_save_different_symbols(
        self, mock_to_csv, mock_config, sample_opportunities_df
    ):
        """Test saving opportunities for different symbols."""
        mock_config.RESULTS_DIR = "/test/results"

        # Save for ETH
        _save_arbitrage_opportunities("ETH", sample_opportunities_df)

        expected_path = os.path.join("/test/results", "ETH_arbitrage_opportunities.csv")
        mock_to_csv.assert_called_once_with(expected_path, index=False)

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv")
    def test_save_opportunities_path_handling(
        self, mock_to_csv, mock_config, sample_opportunities_df
    ):
        """Test correct path handling with different RESULTS_DIR values."""
        mock_config.RESULTS_DIR = "/custom/path/results"

        _save_arbitrage_opportunities("BTC", sample_opportunities_df)

        expected_path = os.path.join(
            "/custom/path/results", "BTC_arbitrage_opportunities.csv"
        )
        mock_to_csv.assert_called_once_with(expected_path, index=False)


class TestSaveSummaryStatistics:
    """Test _save_summary_statistics function."""

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_non_empty_stats(
        self, mock_json_dump, mock_file, mock_config, sample_statistics
    ):
        """Test saving non-empty summary statistics."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_summary_statistics("BTC", sample_statistics)

        # Verify file was opened with correct path
        expected_path = os.path.join("/test/results", "BTC_summary_statistics.json")
        mock_file.assert_called_once_with(expected_path, "w")

        # Verify JSON was dumped
        mock_json_dump.assert_called_once()
        call_args = mock_json_dump.call_args
        assert call_args[1]["indent"] == 2
        assert call_args[1]["default"] == str

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    def test_save_empty_stats(self, mock_file, mock_config):
        """Test that empty/None stats are not saved."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_summary_statistics("BTC", None)

        # Should not open file for None stats
        mock_file.assert_not_called()

        # Empty dict should also not save
        _save_summary_statistics("BTC", {})
        mock_file.assert_not_called()

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_stats_with_timestamp(
        self, mock_json_dump, mock_file, mock_config, sample_statistics
    ):
        """Test saving statistics with timestamp objects."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_summary_statistics("BTC", sample_statistics)

        # Verify default=str is used to handle timestamps
        call_args = mock_json_dump.call_args
        assert call_args[1]["default"] == str

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_stats_different_symbols(
        self, mock_json_dump, mock_file, mock_config, sample_statistics
    ):
        """Test saving statistics for different symbols."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_summary_statistics("ETH", sample_statistics)

        expected_path = os.path.join("/test/results", "ETH_summary_statistics.json")
        mock_file.assert_called_once_with(expected_path, "w")


class TestSaveLeadLagAnalysis:
    """Test _save_lead_lag_analysis function."""

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_non_empty_lead_lag(
        self, mock_json_dump, mock_file, mock_config, sample_lead_lag_results
    ):
        """Test saving non-empty lead-lag analysis results."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_lead_lag_analysis("BTC", sample_lead_lag_results)

        # Verify file was opened with correct path
        expected_path = os.path.join("/test/results", "BTC_lead_lag_analysis.json")
        mock_file.assert_called_once_with(expected_path, "w")

        # Verify JSON was dumped with correct parameters
        mock_json_dump.assert_called_once()
        call_args = mock_json_dump.call_args
        assert call_args[0][0] == sample_lead_lag_results
        assert call_args[1]["indent"] == 2
        assert call_args[1]["default"] == str

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    def test_save_empty_lead_lag(self, mock_file, mock_config):
        """Test that empty/None lead-lag results are not saved."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_lead_lag_analysis("BTC", None)

        # Should not open file for None results
        mock_file.assert_not_called()

        # Empty dict should also not save
        _save_lead_lag_analysis("BTC", {})
        mock_file.assert_not_called()

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_lead_lag_different_symbols(
        self, mock_json_dump, mock_file, mock_config, sample_lead_lag_results
    ):
        """Test saving lead-lag analysis for different symbols."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_lead_lag_analysis("SOL", sample_lead_lag_results)

        expected_path = os.path.join("/test/results", "SOL_lead_lag_analysis.json")
        mock_file.assert_called_once_with(expected_path, "w")


class TestSaveResults:
    """Test save_results function (main entry point)."""

    @patch("src.helpers.persist.config")
    @patch("src.helpers.persist._save_arbitrage_opportunities")
    @patch("src.helpers.persist._save_summary_statistics")
    @patch("src.helpers.persist._save_lead_lag_analysis")
    @patch("os.makedirs")
    def test_save_all_results(
        self,
        mock_makedirs,
        mock_save_lead_lag,
        mock_save_stats,
        mock_save_opps,
        mock_config,
        sample_opportunities_df,
        sample_statistics,
        sample_lead_lag_results,
    ):
        """Test saving all results at once."""
        mock_config.RESULTS_DIR = "/test/results"

        save_results(
            "BTC", sample_opportunities_df, sample_statistics, sample_lead_lag_results
        )

        # Verify results directory is created
        mock_makedirs.assert_called_once_with("/test/results", exist_ok=True)

        # Verify all save functions were called
        mock_save_opps.assert_called_once_with("BTC", sample_opportunities_df)
        mock_save_stats.assert_called_once_with("BTC", sample_statistics)
        mock_save_lead_lag.assert_called_once_with("BTC", sample_lead_lag_results)

    @patch("src.helpers.persist.config")
    @patch("src.helpers.persist._save_arbitrage_opportunities")
    @patch("src.helpers.persist._save_summary_statistics")
    @patch("src.helpers.persist._save_lead_lag_analysis")
    @patch("os.makedirs")
    def test_save_results_with_none_values(
        self,
        mock_makedirs,
        mock_save_lead_lag,
        mock_save_stats,
        mock_save_opps,
        mock_config,
        sample_opportunities_df,
    ):
        """Test saving results when some values are None."""
        mock_config.RESULTS_DIR = "/test/results"

        save_results("BTC", sample_opportunities_df, None, None)

        # Directory should still be created
        mock_makedirs.assert_called_once()

        # All save functions should be called (they handle None internally)
        mock_save_opps.assert_called_once_with("BTC", sample_opportunities_df)
        mock_save_stats.assert_called_once_with("BTC", None)
        mock_save_lead_lag.assert_called_once_with("BTC", None)

    @patch("src.helpers.persist.config")
    @patch("src.helpers.persist._save_arbitrage_opportunities")
    @patch("src.helpers.persist._save_summary_statistics")
    @patch("src.helpers.persist._save_lead_lag_analysis")
    @patch("os.makedirs")
    def test_save_results_directory_creation(
        self,
        mock_makedirs,
        mock_save_lead_lag,
        mock_save_stats,
        mock_save_opps,
        mock_config,
        sample_opportunities_df,
    ):
        """Test that results directory is created if it doesn't exist."""
        mock_config.RESULTS_DIR = "/new/path/results"

        save_results("BTC", sample_opportunities_df, {}, {})

        # Verify makedirs was called with exist_ok=True
        mock_makedirs.assert_called_once_with("/new/path/results", exist_ok=True)

    @patch("src.helpers.persist.config")
    @patch("src.helpers.persist._save_arbitrage_opportunities")
    @patch("src.helpers.persist._save_summary_statistics")
    @patch("src.helpers.persist._save_lead_lag_analysis")
    @patch("os.makedirs")
    def test_save_results_different_symbols(
        self,
        mock_makedirs,
        mock_save_lead_lag,
        mock_save_stats,
        mock_save_opps,
        mock_config,
        sample_opportunities_df,
        sample_statistics,
        sample_lead_lag_results,
    ):
        """Test saving results for different symbols."""
        mock_config.RESULTS_DIR = "/test/results"

        # Save for ETH
        save_results(
            "ETH", sample_opportunities_df, sample_statistics, sample_lead_lag_results
        )

        mock_save_opps.assert_called_once_with("ETH", sample_opportunities_df)
        mock_save_stats.assert_called_once_with("ETH", sample_statistics)
        mock_save_lead_lag.assert_called_once_with("ETH", sample_lead_lag_results)


class TestEdgeCases:
    """Test edge cases and error handling."""

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv")
    def test_save_opportunities_with_special_characters(
        self, mock_to_csv, mock_config, sample_opportunities_df
    ):
        """Test saving with symbol containing special characters."""
        mock_config.RESULTS_DIR = "/test/results"

        _save_arbitrage_opportunities("BTC/USD", sample_opportunities_df)

        expected_path = os.path.join(
            "/test/results", "BTC/USD_arbitrage_opportunities.csv"
        )
        mock_to_csv.assert_called_once_with(expected_path, index=False)

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_stats_with_complex_nested_structure(
        self, mock_json_dump, mock_file, mock_config
    ):
        """Test saving statistics with deeply nested structures."""
        mock_config.RESULTS_DIR = "/test/results"

        complex_stats = {
            "level1": {
                "level2": {
                    "level3": {
                        "value": 123,
                        "timestamp": pd.Timestamp("2025-01-01", tz="UTC"),
                    }
                }
            }
        }

        _save_summary_statistics("BTC", complex_stats)

        # Should handle complex structures with default=str
        mock_json_dump.assert_called_once()
        call_args = mock_json_dump.call_args
        assert call_args[1]["default"] == str

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv", side_effect=IOError("Disk full"))
    def test_save_opportunities_io_error(
        self, mock_to_csv, mock_config, sample_opportunities_df
    ):
        """Test handling of IO errors during save."""
        mock_config.RESULTS_DIR = "/test/results"

        # Should raise the IOError
        with pytest.raises(IOError):
            _save_arbitrage_opportunities("BTC", sample_opportunities_df)

    @patch("src.helpers.persist.config")
    @patch("builtins.open", side_effect=PermissionError("Access denied"))
    def test_save_stats_permission_error(
        self, mock_file, mock_config, sample_statistics
    ):
        """Test handling of permission errors during save."""
        mock_config.RESULTS_DIR = "/test/results"

        # Should raise the PermissionError
        with pytest.raises(PermissionError):
            _save_summary_statistics("BTC", sample_statistics)

    @patch("src.helpers.persist.config")
    @patch("os.makedirs", side_effect=OSError("Cannot create directory"))
    def test_save_results_directory_creation_error(
        self, mock_makedirs, mock_config, sample_opportunities_df
    ):
        """Test handling of errors during directory creation."""
        mock_config.RESULTS_DIR = "/test/results"

        # Should raise the OSError
        with pytest.raises(OSError):
            save_results("BTC", sample_opportunities_df, {}, {})

    @patch("src.helpers.persist.config")
    @patch("pandas.DataFrame.to_csv")
    def test_save_very_large_dataframe(self, mock_to_csv, mock_config):
        """Test saving a very large opportunities dataframe."""
        mock_config.RESULTS_DIR = "/test/results"

        # Create large dataframe
        large_df = pd.DataFrame(
            {
                "timestamp": pd.date_range(
                    "2025-01-01", periods=10000, freq="1s", tz="UTC"
                ),
                "symbol": ["BTC"] * 10000,
                "profit_bps": list(range(10000)),
            }
        )

        _save_arbitrage_opportunities("BTC", large_df)

        # Should still call to_csv
        mock_to_csv.assert_called_once()

    @patch("src.helpers.persist.config")
    @patch("builtins.open", new_callable=mock_open)
    @patch("json.dump")
    def test_save_stats_with_nan_values(self, mock_json_dump, mock_file, mock_config):
        """Test saving statistics containing NaN values."""
        import numpy as np

        mock_config.RESULTS_DIR = "/test/results"

        stats_with_nan = {
            "avg_profit": float("nan"),
            "max_profit": np.nan,
            "min_profit": 5.0,
        }

        _save_summary_statistics("BTC", stats_with_nan)

        # Should handle NaN with default=str
        mock_json_dump.assert_called_once()
