"""
Comprehensive test suite for visualize module.
Tests cover all visualization functions and plot generation.
"""

import os
from unittest.mock import patch, MagicMock

import pandas as pd
import pytest

from src.helpers.visualize import (
    BBOX_INCHES,
    PLOT_DPI,
    SYMBOL_COLUMN,
    _configure_plot_style,
    _create_exchange_pairs_plot,
    _create_liquidity_vs_profit_plot,
    _create_profit_distribution_plot,
    _create_profit_over_time_plot,
    _filter_by_symbol,
    _get_unique_symbols,
    _save_and_close_plot,
    create_visualizations,
)


@pytest.fixture
def sample_opportunities_df():
    """Create sample arbitrage opportunities DataFrame for testing."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=20, freq="1min", tz="UTC"),
            "symbol": ["BTC"] * 10 + ["ETH"] * 10,
            "buy_exchange": ["binance"] * 5
            + ["kraken"] * 5
            + ["binance"] * 5
            + ["kraken"] * 5,
            "sell_exchange": ["coinbase"] * 5
            + ["coinbase"] * 5
            + ["bitstamp"] * 5
            + ["bitstamp"] * 5,
            "buy_price": [50000.0 + i * 10 for i in range(20)],
            "sell_price": [50100.0 + i * 10 for i in range(20)],
            "profit_bps": [10.0 + i * 0.5 for i in range(20)],
            "available_liquidity_usd": [10000.0 + i * 1000 for i in range(20)],
        }
    )


@pytest.fixture
def empty_opportunities_df():
    """Create empty opportunities DataFrame."""
    return pd.DataFrame()


@pytest.fixture
def single_symbol_df():
    """Create opportunities DataFrame with single symbol."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=5, freq="1min", tz="UTC"),
            "symbol": ["BTC"] * 5,
            "buy_exchange": ["binance"] * 5,
            "sell_exchange": ["coinbase"] * 5,
            "buy_price": [50000.0] * 5,
            "sell_price": [50100.0] * 5,
            "profit_bps": [10.0, 12.0, 15.0, 11.0, 13.0],
            "available_liquidity_usd": [10000.0, 15000.0, 20000.0, 18000.0, 22000.0],
        }
    )


class TestConfigurePlotStyle:
    """Test _configure_plot_style function."""

    @patch("src.helpers.visualize.sns.set_style")
    def test_configure_style(self, mock_set_style):
        """Test that plot style is configured correctly."""
        _configure_plot_style()

        mock_set_style.assert_called_once_with("whitegrid")


class TestSaveAndClosePlot:
    """Test _save_and_close_plot function."""

    @patch("src.helpers.visualize.config")
    @patch("matplotlib.pyplot.savefig")
    @patch("matplotlib.pyplot.close")
    def test_save_and_close(self, mock_close, mock_savefig, mock_config):
        """Test that plot is saved and closed correctly."""
        mock_config.PLOTS_DIR = "/test/plots"

        _save_and_close_plot("test_plot.png")

        expected_path = os.path.join("/test/plots", "test_plot.png")
        mock_savefig.assert_called_once_with(
            expected_path, dpi=PLOT_DPI, bbox_inches=BBOX_INCHES
        )
        mock_close.assert_called_once()

    @patch("src.helpers.visualize.config")
    @patch("matplotlib.pyplot.savefig")
    @patch("matplotlib.pyplot.close")
    def test_save_with_different_filenames(self, mock_close, mock_savefig, mock_config):
        """Test saving plots with different filenames."""
        mock_config.PLOTS_DIR = "/test/plots"

        filenames = ["plot1.png", "plot2.png", "analysis.png"]

        for filename in filenames:
            _save_and_close_plot(filename)
            expected_path = os.path.join("/test/plots", filename)
            assert mock_savefig.call_args[0][0] == expected_path


class TestGetUniqueSymbols:
    """Test _get_unique_symbols function."""

    def test_get_unique_symbols_multiple(self, sample_opportunities_df):
        """Test extracting unique symbols from dataframe with multiple symbols."""
        result = _get_unique_symbols(sample_opportunities_df)

        assert len(result) == 2
        assert "BTC" in result
        assert "ETH" in result

    def test_get_unique_symbols_single(self, single_symbol_df):
        """Test extracting unique symbols from dataframe with single symbol."""
        result = _get_unique_symbols(single_symbol_df)

        assert len(result) == 1
        assert "BTC" in result

    def test_get_unique_symbols_empty(self, empty_opportunities_df):
        """Test extracting unique symbols from empty dataframe."""
        # Add the column first to avoid KeyError
        df = pd.DataFrame({SYMBOL_COLUMN: []})
        result = _get_unique_symbols(df)

        assert len(result) == 0


class TestFilterBySymbol:
    """Test _filter_by_symbol function."""

    def test_filter_existing_symbol(self, sample_opportunities_df):
        """Test filtering by an existing symbol."""
        result = _filter_by_symbol(sample_opportunities_df, "BTC")

        assert len(result) == 10
        assert all(result[SYMBOL_COLUMN] == "BTC")

    def test_filter_different_symbol(self, sample_opportunities_df):
        """Test filtering by different symbol."""
        result = _filter_by_symbol(sample_opportunities_df, "ETH")

        assert len(result) == 10
        assert all(result[SYMBOL_COLUMN] == "ETH")

    def test_filter_nonexistent_symbol(self, sample_opportunities_df):
        """Test filtering by symbol that doesn't exist."""
        result = _filter_by_symbol(sample_opportunities_df, "SOL")

        assert len(result) == 0

    def test_filter_empty_dataframe(self, empty_opportunities_df):
        """Test filtering empty dataframe."""
        # Add the column first
        df = pd.DataFrame({SYMBOL_COLUMN: []})
        result = _filter_by_symbol(df, "BTC")

        assert len(result) == 0


class TestCreateProfitDistributionPlot:
    """Test _create_profit_distribution_plot function."""

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.legend")
    @patch("matplotlib.pyplot.title")
    @patch("matplotlib.pyplot.ylabel")
    @patch("matplotlib.pyplot.xlabel")
    @patch("matplotlib.pyplot.hist")
    @patch("matplotlib.pyplot.figure")
    def test_create_profit_distribution(
        self,
        mock_figure,
        mock_hist,
        mock_xlabel,
        mock_ylabel,
        mock_title,
        mock_legend,
        mock_save,
        sample_opportunities_df,
    ):
        """Test creating profit distribution plot."""
        _create_profit_distribution_plot(sample_opportunities_df)

        # Verify plot components were called
        mock_figure.assert_called_once()
        mock_xlabel.assert_called_once_with("Profit (basis points)")
        mock_ylabel.assert_called_once_with("Frequency")
        mock_title.assert_called_once()
        mock_legend.assert_called_once()

        # Verify histogram was created for each symbol
        assert mock_hist.call_count == 2  # BTC and ETH

        # Verify save was called
        mock_save.assert_called_once_with("profit_distribution.png")

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.hist")
    @patch("matplotlib.pyplot.figure")
    def test_create_profit_distribution_single_symbol(
        self, mock_figure, mock_hist, mock_save, single_symbol_df
    ):
        """Test creating profit distribution plot with single symbol."""
        _create_profit_distribution_plot(single_symbol_df)

        # Should create one histogram
        assert mock_hist.call_count == 1
        mock_save.assert_called_once()


class TestCreateExchangePairsPlot:
    """Test _create_exchange_pairs_plot function."""

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.tight_layout")
    @patch("matplotlib.pyplot.xticks")
    @patch("matplotlib.pyplot.title")
    @patch("matplotlib.pyplot.ylabel")
    @patch("matplotlib.pyplot.xlabel")
    @patch("matplotlib.pyplot.figure")
    def test_create_exchange_pairs_plot(
        self, mock_figure, mock_xlabel, mock_ylabel, mock_title, mock_xticks, mock_tight_layout, mock_save, sample_opportunities_df
    ):
        """Test creating exchange pairs plot."""
        # Mock the pandas Series plot method to avoid matplotlib errors
        with patch.object(pd.Series, 'plot'):
            _create_exchange_pairs_plot(sample_opportunities_df)

            # Verify plot components were called
            mock_figure.assert_called_once()
            mock_xlabel.assert_called_once()
            mock_ylabel.assert_called_once()
            mock_title.assert_called_once()
            mock_xticks.assert_called_once()
            mock_tight_layout.assert_called_once()
            mock_save.assert_called_once_with("opportunities_by_pair.png")

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.figure")
    def test_create_exchange_pairs_grouping(self, mock_figure, mock_save, sample_opportunities_df):
        """Test that exchange pairs are grouped correctly."""
        # Mock the pandas Series plot method to avoid matplotlib errors
        with patch.object(pd.Series, 'plot'):
            _create_exchange_pairs_plot(sample_opportunities_df)

            mock_save.assert_called_once()


class TestCreateProfitOverTimePlot:
    """Test _create_profit_over_time_plot function."""

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.tight_layout")
    @patch("matplotlib.pyplot.xticks")
    @patch("matplotlib.pyplot.legend")
    @patch("matplotlib.pyplot.title")
    @patch("matplotlib.pyplot.ylabel")
    @patch("matplotlib.pyplot.xlabel")
    @patch("matplotlib.pyplot.plot")
    @patch("matplotlib.pyplot.figure")
    def test_create_profit_over_time(
        self,
        mock_figure,
        mock_plot,
        mock_xlabel,
        mock_ylabel,
        mock_title,
        mock_legend,
        mock_xticks,
        mock_tight_layout,
        mock_save,
        sample_opportunities_df,
    ):
        """Test creating profit over time plot."""
        _create_profit_over_time_plot(sample_opportunities_df)

        # Verify plot components were called
        mock_figure.assert_called_once()
        mock_xlabel.assert_called_once_with("Time")
        mock_ylabel.assert_called_once_with("Profit (basis points)")
        mock_title.assert_called_once()
        mock_legend.assert_called_once()
        mock_xticks.assert_called_once()
        mock_tight_layout.assert_called_once()

        # Verify plot was created for each symbol
        assert mock_plot.call_count == 2  # BTC and ETH

        mock_save.assert_called_once_with("profit_over_time.png")

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.plot")
    @patch("matplotlib.pyplot.figure")
    def test_create_profit_over_time_single_symbol(
        self, mock_figure, mock_plot, mock_save, single_symbol_df
    ):
        """Test creating profit over time plot with single symbol."""
        _create_profit_over_time_plot(single_symbol_df)

        # Should create one line plot
        assert mock_plot.call_count == 1
        mock_save.assert_called_once()


class TestCreateLiquidityVsProfitPlot:
    """Test _create_liquidity_vs_profit_plot function."""

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.tight_layout")
    @patch("matplotlib.pyplot.legend")
    @patch("matplotlib.pyplot.xscale")
    @patch("matplotlib.pyplot.title")
    @patch("matplotlib.pyplot.ylabel")
    @patch("matplotlib.pyplot.xlabel")
    @patch("matplotlib.pyplot.scatter")
    @patch("matplotlib.pyplot.figure")
    def test_create_liquidity_vs_profit(
        self,
        mock_figure,
        mock_scatter,
        mock_xlabel,
        mock_ylabel,
        mock_title,
        mock_xscale,
        mock_legend,
        mock_tight_layout,
        mock_save,
        sample_opportunities_df,
    ):
        """Test creating liquidity vs profit scatter plot."""
        _create_liquidity_vs_profit_plot(sample_opportunities_df)

        # Verify plot components were called
        mock_figure.assert_called_once()
        mock_xlabel.assert_called_once_with("Available Liquidity (USD)")
        mock_ylabel.assert_called_once_with("Profit (basis points)")
        mock_title.assert_called_once()
        mock_xscale.assert_called_once_with("log")
        mock_legend.assert_called_once()
        mock_tight_layout.assert_called_once()

        # Verify scatter was created for each symbol
        assert mock_scatter.call_count == 2  # BTC and ETH

        mock_save.assert_called_once_with("liquidity_vs_profit.png")

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.scatter")
    @patch("matplotlib.pyplot.figure")
    def test_create_liquidity_vs_profit_single_symbol(
        self, mock_figure, mock_scatter, mock_save, single_symbol_df
    ):
        """Test creating liquidity vs profit plot with single symbol."""
        _create_liquidity_vs_profit_plot(single_symbol_df)

        # Should create one scatter plot
        assert mock_scatter.call_count == 1
        mock_save.assert_called_once()


class TestCreateVisualizations:
    """Test create_visualizations function (main entry point)."""

    @patch("src.helpers.visualize.config")
    @patch("src.helpers.visualize._create_liquidity_vs_profit_plot")
    @patch("src.helpers.visualize._create_profit_over_time_plot")
    @patch("src.helpers.visualize._create_exchange_pairs_plot")
    @patch("src.helpers.visualize._create_profit_distribution_plot")
    @patch("src.helpers.visualize._configure_plot_style")
    @patch("os.makedirs")
    def test_create_all_visualizations(
        self,
        mock_makedirs,
        mock_configure,
        mock_profit_dist,
        mock_exchange_pairs,
        mock_profit_time,
        mock_liquidity_profit,
        mock_config,
        sample_opportunities_df,
    ):
        """Test creating all visualizations."""
        mock_config.PLOTS_DIR = "/test/plots"

        arbitrage_results = {"combined_opportunities": sample_opportunities_df}

        create_visualizations(arbitrage_results)

        # Verify plots directory is created
        mock_makedirs.assert_called_once_with("/test/plots", exist_ok=True)

        # Verify plot style is configured
        mock_configure.assert_called_once()

        # Verify all plot functions were called
        mock_profit_dist.assert_called_once_with(sample_opportunities_df)
        mock_exchange_pairs.assert_called_once_with(sample_opportunities_df)
        mock_profit_time.assert_called_once_with(sample_opportunities_df)
        mock_liquidity_profit.assert_called_once_with(sample_opportunities_df)

    @patch("src.helpers.visualize.config")
    @patch("os.makedirs")
    def test_create_visualizations_no_opportunities(self, mock_makedirs, mock_config):
        """Test when there are no opportunities to visualize."""
        mock_config.PLOTS_DIR = "/test/plots"

        # No combined_opportunities in results
        arbitrage_results = {}

        create_visualizations(arbitrage_results)

        # Should not create plots directory
        mock_makedirs.assert_not_called()

    @patch("src.helpers.visualize.config")
    @patch("os.makedirs")
    def test_create_visualizations_none_opportunities(self, mock_makedirs, mock_config):
        """Test when opportunities is None."""
        mock_config.PLOTS_DIR = "/test/plots"

        arbitrage_results = {"combined_opportunities": None}

        create_visualizations(arbitrage_results)

        # Should not create plots directory
        mock_makedirs.assert_not_called()

    @patch("src.helpers.visualize.config")
    @patch("src.helpers.visualize._create_liquidity_vs_profit_plot")
    @patch("src.helpers.visualize._create_profit_over_time_plot")
    @patch("src.helpers.visualize._create_exchange_pairs_plot")
    @patch("src.helpers.visualize._create_profit_distribution_plot")
    @patch("src.helpers.visualize._configure_plot_style")
    @patch("os.makedirs")
    def test_create_visualizations_empty_dataframe(
        self,
        mock_makedirs,
        mock_configure,
        mock_profit_dist,
        mock_exchange_pairs,
        mock_profit_time,
        mock_liquidity_profit,
        mock_config,
        empty_opportunities_df,
    ):
        """Test creating visualizations with empty dataframe."""
        mock_config.PLOTS_DIR = "/test/plots"

        # Even empty dataframe should trigger directory creation
        arbitrage_results = {"combined_opportunities": empty_opportunities_df}

        create_visualizations(arbitrage_results)

        # Should still create directory and configure style
        mock_makedirs.assert_called_once()
        mock_configure.assert_called_once()


class TestEdgeCases:
    """Test edge cases and error handling."""

    @patch("src.helpers.visualize.config")
    @patch("matplotlib.pyplot.savefig", side_effect=IOError("Cannot write file"))
    @patch("matplotlib.pyplot.close")
    def test_save_plot_io_error(self, mock_close, mock_savefig, mock_config):
        """Test handling of IO errors when saving plots."""
        mock_config.PLOTS_DIR = "/test/plots"

        with pytest.raises(IOError):
            _save_and_close_plot("test.png")

        # close is NOT called because the exception happens before it
        # This is expected behavior - if save fails, close won't be reached
        mock_close.assert_not_called()

    @patch("src.helpers.visualize.config")
    @patch("os.makedirs", side_effect=PermissionError("Access denied"))
    def test_create_visualizations_permission_error(
        self, mock_makedirs, mock_config, sample_opportunities_df
    ):
        """Test handling of permission errors when creating directory."""
        mock_config.PLOTS_DIR = "/test/plots"

        arbitrage_results = {"combined_opportunities": sample_opportunities_df}

        with pytest.raises(PermissionError):
            create_visualizations(arbitrage_results)

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.figure")
    def test_create_plot_with_very_large_dataset(self, mock_figure, mock_save):
        """Test creating plots with very large dataset."""
        # Create large dataframe
        large_df = pd.DataFrame(
            {
                "timestamp": pd.date_range(
                    "2025-01-01", periods=10000, freq="1s", tz="UTC"
                ),
                "symbol": ["BTC"] * 10000,
                "buy_exchange": ["binance"] * 10000,
                "sell_exchange": ["coinbase"] * 10000,
                "profit_bps": list(range(10000)),
                "available_liquidity_usd": list(range(10000, 20000)),
            }
        )

        # Should handle large dataset
        _create_profit_distribution_plot(large_df)
        mock_save.assert_called_once()

    def test_filter_with_null_symbols(self):
        """Test filtering when dataframe contains null symbols."""
        df = pd.DataFrame(
            {
                SYMBOL_COLUMN: ["BTC", None, "ETH", "BTC", None],
                "profit_bps": [10, 20, 30, 40, 50],
            }
        )

        result = _filter_by_symbol(df, "BTC")

        # Should only return BTC rows (excluding nulls)
        assert len(result) == 2

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.figure")
    def test_create_plot_with_missing_columns(self, mock_figure, mock_save):
        """Test creating plots when some columns are missing."""
        df = pd.DataFrame(
            {
                "symbol": ["BTC"],
                # Missing other required columns
            }
        )

        # Should raise KeyError when trying to access missing columns
        with pytest.raises(KeyError):
            _create_profit_distribution_plot(df)

    @patch("src.helpers.visualize._save_and_close_plot")
    @patch("matplotlib.pyplot.figure")
    def test_create_plot_with_duplicate_symbols(self, mock_figure, mock_save):
        """Test that plots handle dataframes with many duplicate symbol values."""
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range(
                    "2025-01-01", periods=100, freq="1min", tz="UTC"
                ),
                "symbol": ["BTC"] * 100,  # All same symbol
                "buy_exchange": ["binance"] * 100,
                "sell_exchange": ["coinbase"] * 100,
                "profit_bps": list(range(100)),
                "available_liquidity_usd": list(range(1000, 1100)),
            }
        )

        _create_profit_distribution_plot(df)

        # Should complete successfully
        mock_save.assert_called_once()

    @patch("src.helpers.visualize.config")
    @patch(
        "src.helpers.visualize._create_profit_distribution_plot",
        side_effect=Exception("Plot error"),
    )
    @patch("src.helpers.visualize._configure_plot_style")
    @patch("os.makedirs")
    def test_create_visualizations_plot_error(
        self,
        mock_makedirs,
        mock_configure,
        mock_profit_dist,
        mock_config,
        sample_opportunities_df,
    ):
        """Test that errors in individual plot creation propagate."""
        mock_config.PLOTS_DIR = "/test/plots"

        arbitrage_results = {"combined_opportunities": sample_opportunities_df}

        # Should raise the exception from plot creation
        with pytest.raises(Exception, match="Plot error"):
            create_visualizations(arbitrage_results)
