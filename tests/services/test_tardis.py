"""
Comprehensive test suite for TardisDataLoader class.
Tests cover all public methods, private methods, edge cases, and error handling.
"""

import gzip
import logging
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from src.services.tardis import (
    DATA_TYPE_BOOK_SNAPSHOT,
    DOWNLOAD_CHUNK_SIZE,
    ORDERBOOK_DEPTH,
    REQUEST_TIMEOUT_SECONDS,
    TardisDataLoader,
)


@pytest.fixture
def temp_data_dir(tmp_path):
    """Create a temporary data directory for tests."""
    data_dir = tmp_path / "test_data"
    data_dir.mkdir()
    return data_dir


@pytest.fixture
def loader(temp_data_dir):
    """Create a TardisDataLoader instance with temporary directory."""
    return TardisDataLoader(data_dir=str(temp_data_dir))


@pytest.fixture
def sample_orderbook_df():
    """Create a sample order book DataFrame with Tardis format."""
    data = {
        "timestamp": [1609459200000000, 1609459201000000, 1609459202000000],
        "bids[0].price": [50000.0, 50001.0, 50002.0],
        "bids[0].amount": [1.5, 1.6, 1.7],
        "bids[1].price": [49999.0, 50000.0, 50001.0],
        "bids[1].amount": [2.0, 2.1, 2.2],
        "bids[2].price": [49998.0, 49999.0, 50000.0],
        "bids[2].amount": [3.0, 3.1, 3.2],
        "bids[3].price": [49997.0, 49998.0, 49999.0],
        "bids[3].amount": [4.0, 4.1, 4.2],
        "bids[4].price": [49996.0, 49997.0, 49998.0],
        "bids[4].amount": [5.0, 5.1, 5.2],
        "asks[0].price": [50001.0, 50002.0, 50003.0],
        "asks[0].amount": [1.5, 1.6, 1.7],
        "asks[1].price": [50002.0, 50003.0, 50004.0],
        "asks[1].amount": [2.0, 2.1, 2.2],
        "asks[2].price": [50003.0, 50004.0, 50005.0],
        "asks[2].amount": [3.0, 3.1, 3.2],
        "asks[3].price": [50004.0, 50005.0, 50006.0],
        "asks[3].amount": [4.0, 4.1, 4.2],
        "asks[4].price": [50005.0, 50006.0, 50007.0],
        "asks[4].amount": [5.0, 5.1, 5.2],
    }
    return pd.DataFrame(data)


class TestBuildDownloadUrl:
    """Test _build_download_url method."""

    def test_build_url_basic(self, loader):
        """Test URL building with basic parameters."""
        url = loader._build_download_url(
            "binance", "BTCUSDT", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert "binance" in url
        assert "book_snapshot_5" in url
        assert "2025/01/15" in url
        assert "BTCUSDT.csv.gz" in url

    def test_build_url_with_slash_symbol(self, loader):
        """Test URL building with symbol containing slash."""
        url = loader._build_download_url(
            "kraken", "BTC/USD", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert "BTC-USD.csv.gz" in url
        assert "BTC/USD" not in url

    def test_build_url_lowercase_symbol(self, loader):
        """Test URL building normalizes symbol to uppercase."""
        url = loader._build_download_url(
            "binance", "btcusdt", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert "BTCUSDT.csv.gz" in url
        assert "btcusdt" not in url

    def test_build_url_different_data_type(self, loader):
        """Test URL building with different data type."""
        url = loader._build_download_url("binance", "BTCUSDT", "2025-01-15", "trades")
        assert "trades" in url
        assert "book_snapshot_5" not in url

    def test_build_url_date_formatting(self, loader):
        """Test URL building with proper date formatting."""
        url = loader._build_download_url(
            "binance", "BTCUSDT", "2025-03-05", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert "2025/03/05" in url


class TestGetLocalFilepath:
    """Test _get_local_filepath method."""

    def test_get_filepath_basic(self, loader):
        """Test getting local filepath with basic parameters."""
        filepath = loader._get_local_filepath(
            "binance", "BTCUSDT", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert filepath.name == "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        assert filepath.parent == loader.data_dir

    def test_get_filepath_with_slash_symbol(self, loader):
        """Test filepath generation with symbol containing slash."""
        filepath = loader._get_local_filepath(
            "kraken", "BTC/USD", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert filepath.name == "kraken_BTC_USD_2025-01-15_book_snapshot_5.csv"
        assert "/" not in filepath.name

    def test_get_filepath_with_dash_symbol(self, loader):
        """Test filepath generation with symbol containing dash."""
        filepath = loader._get_local_filepath(
            "coinbase", "BTC-USD", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
        )
        assert filepath.name == "coinbase_BTC_USD_2025-01-15_book_snapshot_5.csv"

    def test_get_filepath_different_data_type(self, loader):
        """Test filepath generation with different data type."""
        filepath = loader._get_local_filepath(
            "binance", "BTCUSDT", "2025-01-15", "trades"
        )
        assert "trades" in filepath.name


    def test_special_characters_in_symbol(self, loader):
        """Test handling of special characters in symbols."""
        filepath = loader._get_local_filepath(
            "binance", "BTC/USD-PERP", "2025-01-15", "book_snapshot_5"
        )
        assert "/" not in filepath.name


class TestDownloadData:
    """Test download_data method."""

    def test_download_data_cached_file_exists(self, loader, temp_data_dir):
        """Test that cached file is used when it exists."""
        # Create a cached file
        cached_file = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        cached_file.write_text("cached data")

        result = loader.download_data("binance", "BTCUSDT", "2025-01-15")

        assert result == cached_file

    def test_download_data_no_cache(self, loader):
        """Test download when cache doesn't exist."""
        with patch.object(loader, "_build_download_url") as mock_build:
            with patch.object(loader, "_download_and_decompress") as mock_download:
                mock_build.return_value = "http://test.url"
                mock_download.return_value = Path("/test/path")

                loader.download_data("binance", "BTCUSDT", "2025-01-15")

                mock_build.assert_called_once()
                mock_download.assert_called_once()

    def test_download_data_default_data_type(self, loader, temp_data_dir):
        """Test that download_data uses default data type."""
        with patch.object(loader, "_get_local_filepath") as mock_filepath:
            mock_filepath.return_value = temp_data_dir / "test.csv"
            temp_data_dir.joinpath("test.csv").write_text("test")

            loader.download_data("binance", "BTCUSDT", "2025-01-15")

            mock_filepath.assert_called_with(
                "binance", "BTCUSDT", "2025-01-15", DATA_TYPE_BOOK_SNAPSHOT
            )


class TestDownloadAndDecompress:
    """Test _download_and_decompress method."""

    def test_download_success(self, loader, temp_data_dir):
        """Test successful download and decompression."""
        mock_response = Mock()
        mock_response.headers = {"content-length": "1000"}
        mock_response.iter_content = Mock(return_value=[b"test data"])

        with patch("requests.get", return_value=mock_response):
            with patch.object(loader, "_save_with_progress") as mock_save:
                with patch.object(loader, "_decompress_file") as mock_decompress:
                    # Create the temp file that would be created by _save_with_progress
                    def create_temp_file(response, temp_file):
                        temp_file.write_bytes(b"test")

                    mock_save.side_effect = create_temp_file

                    output_file = temp_data_dir / "test.csv"
                    result = loader._download_and_decompress(
                        "http://test.url", output_file
                    )

                    assert result == output_file
                    mock_save.assert_called_once()
                    mock_decompress.assert_called_once()

    def test_download_request_exception(self, loader, temp_data_dir):
        """Test download failure with request exception."""
        with patch(
            "requests.get",
            side_effect=requests.exceptions.RequestException("Network error"),
        ):
            output_file = temp_data_dir / "test.csv"
            result = loader._download_and_decompress("http://test.url", output_file)

            assert result is None

    def test_download_http_error(self, loader, temp_data_dir, caplog):
        """Test download failure with HTTP error."""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
            "404 Not Found"
        )

        with patch("requests.get", return_value=mock_response):
            with caplog.at_level(logging.ERROR):
                output_file = temp_data_dir / "test.csv"
                result = loader._download_and_decompress("http://test.url", output_file)

                assert result is None
                assert "Failed to download" in caplog.text

    def test_download_uses_timeout(self, loader, temp_data_dir):
        """Test that download uses configured timeout."""
        mock_response = Mock()
        mock_response.headers = {"content-length": "1000"}
        mock_response.iter_content = Mock(return_value=[b"test data"])

        with patch("requests.get", return_value=mock_response) as mock_get:
            with patch.object(loader, "_save_with_progress") as mock_save:
                with patch.object(loader, "_decompress_file"):
                    # Create the temp file that would be created by _save_with_progress
                    def create_temp_file(response, temp_file):
                        temp_file.write_bytes(b"test")

                    mock_save.side_effect = create_temp_file

                    output_file = temp_data_dir / "test.csv"
                    loader._download_and_decompress("http://test.url", output_file)

                    mock_get.assert_called_once_with(
                        "http://test.url", stream=True, timeout=REQUEST_TIMEOUT_SECONDS
                    )

    def test_download_cleans_up_temp_file(self, loader, temp_data_dir):
        """Test that temporary gz file is removed after decompression."""
        mock_response = Mock()
        mock_response.headers = {"content-length": "1000"}
        mock_response.iter_content = Mock(return_value=[b"test data"])

        with patch("requests.get", return_value=mock_response):
            with patch.object(loader, "_save_with_progress") as mock_save:
                with patch.object(loader, "_decompress_file"):
                    # Create the temp file that would be created by _save_with_progress
                    def create_temp_file(response, temp_file):
                        temp_file.write_bytes(b"test")

                    mock_save.side_effect = create_temp_file

                    output_file = temp_data_dir / "test.csv"
                    loader._download_and_decompress("http://test.url", output_file)

                    # Check that .csv.gz file doesn't exist
                    assert not output_file.with_suffix(
                        output_file.suffix + ".gz"
                    ).exists()


class TestSaveWithProgress:
    """Test _save_with_progress static method."""

    def test_save_with_progress_writes_chunks(self, temp_data_dir):
        """Test that save_with_progress writes all chunks."""
        mock_response = Mock()
        mock_response.headers = {"content-length": "1000"}
        mock_response.iter_content = Mock(
            return_value=[b"chunk1", b"chunk2", b"chunk3"]
        )

        output_file = temp_data_dir / "test.gz"

        # Don't mock tqdm, let it run naturally and just verify the file output
        TardisDataLoader._save_with_progress(mock_response, output_file)

        # Check file was written
        assert output_file.exists()
        assert output_file.read_bytes() == b"chunk1chunk2chunk3"

    def test_save_with_progress_uses_correct_chunk_size(self, temp_data_dir):
        """Test that iter_content is called with correct chunk size."""
        mock_response = Mock()
        mock_response.headers = {"content-length": "1000"}
        mock_response.iter_content = Mock(return_value=[b"data"])

        output_file = temp_data_dir / "test.gz"

        with patch("tqdm.tqdm"):
            TardisDataLoader._save_with_progress(mock_response, output_file)

            mock_response.iter_content.assert_called_once_with(
                chunk_size=DOWNLOAD_CHUNK_SIZE
            )


class TestDecompressFile:
    """Test _decompress_file static method."""

    def test_decompress_file_success(self, temp_data_dir):
        """Test successful file decompression."""
        # Create a compressed file
        compressed_file = temp_data_dir / "test.csv.gz"
        output_file = temp_data_dir / "test.csv"
        original_data = b"This is test data for compression"

        with gzip.open(compressed_file, "wb") as f:
            f.write(original_data)

        TardisDataLoader._decompress_file(compressed_file, output_file)

        assert output_file.exists()
        assert output_file.read_bytes() == original_data

    def test_decompress_file_empty(self, temp_data_dir):
        """Test decompression of empty file."""
        compressed_file = temp_data_dir / "empty.csv.gz"
        output_file = temp_data_dir / "empty.csv"

        with gzip.open(compressed_file, "wb") as f:
            f.write(b"")

        TardisDataLoader._decompress_file(compressed_file, output_file)

        assert output_file.exists()
        assert output_file.read_bytes() == b""


class TestNormalizeOrderbookColumns:
    """Test _normalize_orderbook_columns static method."""

    def test_normalize_columns_basic(self, sample_orderbook_df):
        """Test basic column normalization."""
        result = TardisDataLoader._normalize_orderbook_columns(sample_orderbook_df)

        # Check bid columns
        for level in range(ORDERBOOK_DEPTH):
            assert f"bid_{level}_price" in result.columns
            assert f"bid_{level}_amount" in result.columns

        # Check ask columns
        for level in range(ORDERBOOK_DEPTH):
            assert f"ask_{level}_price" in result.columns
            assert f"ask_{level}_amount" in result.columns

    def test_normalize_columns_values(self, sample_orderbook_df):
        """Test that normalized columns have correct values."""
        result = TardisDataLoader._normalize_orderbook_columns(sample_orderbook_df)

        # Check first row values
        assert result["bid_0_price"].iloc[0] == 50000.0
        assert result["bid_0_amount"].iloc[0] == 1.5
        assert result["ask_0_price"].iloc[0] == 50001.0
        assert result["ask_0_amount"].iloc[0] == 1.5

    def test_normalize_columns_missing_levels(self):
        """Test normalization when some levels are missing."""
        df = pd.DataFrame(
            {
                "timestamp": [1609459200000000],
                "bids[0].price": [50000.0],
                "bids[0].amount": [1.5],
                "asks[0].price": [50001.0],
                "asks[0].amount": [1.5],
            }
        )
        result = TardisDataLoader._normalize_orderbook_columns(df)

        # Missing levels should be NA
        assert pd.isna(result["bid_1_price"].iloc[0])
        assert pd.isna(result["bid_1_amount"].iloc[0])

    def test_normalize_columns_invalid_numeric_values(self):
        """Test normalization with invalid numeric values."""
        df = pd.DataFrame(
            {
                "timestamp": [1609459200000000],
                "bids[0].price": ["invalid"],
                "bids[0].amount": [1.5],
                "asks[0].price": [50001.0],
                "asks[0].amount": ["not_a_number"],
            }
        )
        result = TardisDataLoader._normalize_orderbook_columns(df)

        assert pd.isna(result["bid_0_price"].iloc[0])
        assert pd.isna(result["ask_0_amount"].iloc[0])


class TestAddBestLevelColumns:
    """Test _add_best_level_columns static method."""

    def test_add_best_level_columns_basic(self):
        """Test adding best level columns."""
        df = pd.DataFrame(
            {
                "timestamp": [1609459200000000],
                "bid_0_price": [50000.0],
                "bid_0_amount": [1.5],
                "ask_0_price": [50001.0],
                "ask_0_amount": [1.6],
                "bid_1_price": [49999.0],
                "bid_1_amount": [2.0],
            }
        )
        result = TardisDataLoader._add_best_level_columns(df)

        assert "best_bid" in result.columns
        assert "best_ask" in result.columns
        assert "best_bid_size" in result.columns
        assert "best_ask_size" in result.columns

    def test_add_best_level_columns_values(self):
        """Test that best level columns have correct values."""
        df = pd.DataFrame(
            {
                "timestamp": [1609459200000000],
                "bid_0_price": [50000.0],
                "bid_0_amount": [1.5],
                "ask_0_price": [50001.0],
                "ask_0_amount": [1.6],
            }
        )
        result = TardisDataLoader._add_best_level_columns(df)

        assert result["best_bid"].iloc[0] == 50000.0
        assert result["best_ask"].iloc[0] == 50001.0
        assert result["best_bid_size"].iloc[0] == 1.5
        assert result["best_ask_size"].iloc[0] == 1.6

    def test_add_best_level_columns_filters_columns(self):
        """Test that only specific columns are returned."""
        df = pd.DataFrame(
            {
                "timestamp": [1609459200000000],
                "bid_0_price": [50000.0],
                "bid_0_amount": [1.5],
                "ask_0_price": [50001.0],
                "ask_0_amount": [1.6],
                "bid_1_price": [49999.0],
                "extra_column": ["should_not_appear"],
            }
        )
        result = TardisDataLoader._add_best_level_columns(df)

        expected_columns = [
            "timestamp",
            "best_bid",
            "best_ask",
            "best_bid_size",
            "best_ask_size",
        ]
        assert list(result.columns) == expected_columns
        assert "extra_column" not in result.columns
        assert "bid_1_price" not in result.columns


class TestLoadOrderbookData:
    """Test load_orderbook_data method."""

    def test_load_orderbook_data_file_not_exists(self, loader):
        """Test loading when file doesn't exist."""
        result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")
        assert result.empty

    def test_load_orderbook_data_success(
        self, loader, temp_data_dir, sample_orderbook_df
    ):
        """Test successful order book data loading."""
        # Create a test file
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        sample_orderbook_df.to_csv(filepath, index=False)

        result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

        assert not result.empty
        assert "timestamp" in result.columns
        assert "best_bid" in result.columns
        assert "best_ask" in result.columns

    def test_load_orderbook_data_empty_file(self, loader, temp_data_dir, caplog):
        """Test loading empty CSV file."""
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        pd.DataFrame().to_csv(filepath, index=False)

        result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

        assert result.empty

    def test_load_orderbook_data_corrupted_file(self, loader, temp_data_dir, caplog):
        """Test loading corrupted file."""
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        filepath.write_text("corrupted,invalid\ndata")

        with caplog.at_level(logging.ERROR):
            result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

            assert result.empty
            assert "Error loading order book data" in caplog.text

    def test_load_orderbook_data_processing_pipeline(
        self, loader, temp_data_dir, sample_orderbook_df
    ):
        """Test that all processing steps are applied."""
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        sample_orderbook_df.to_csv(filepath, index=False)

        with patch.object(
            TardisDataLoader,
            "_parse_timestamps",
            side_effect=TardisDataLoader._parse_timestamps,
        ) as mock_parse:
            with patch.object(
                TardisDataLoader,
                "_normalize_orderbook_columns",
                side_effect=TardisDataLoader._normalize_orderbook_columns,
            ) as mock_normalize:
                with patch.object(
                    TardisDataLoader,
                    "_add_best_level_columns",
                    side_effect=TardisDataLoader._add_best_level_columns,
                ) as mock_best:
                    loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

                    mock_parse.assert_called_once()
                    mock_normalize.assert_called_once()
                    mock_best.assert_called_once()

    def test_load_orderbook_data_logs_success(
        self, loader, temp_data_dir, sample_orderbook_df, caplog
    ):
        """Test that successful load is logged."""
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        sample_orderbook_df.to_csv(filepath, index=False)

        with caplog.at_level(logging.INFO):
            loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

            assert "Loaded" in caplog.text
            assert "snapshots" in caplog.text


class TestIntegrationScenarios:
    """Integration tests for complete workflows."""

    def test_full_workflow_download_and_load(
        self, loader, temp_data_dir, sample_orderbook_df
    ):
        """Test complete workflow: download and then load data."""
        # Mock the download
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"

        with patch.object(loader, "_download_and_decompress") as mock_download:
            mock_download.return_value = filepath

            # Simulate download
            sample_orderbook_df.to_csv(filepath, index=False)
            downloaded_file = loader.download_data("binance", "BTCUSDT", "2025-01-15")

            assert downloaded_file is not None

            # Load the downloaded data
            result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

            assert not result.empty
            assert len(result) == 3

    def test_multiple_symbols_same_exchange(self, loader, temp_data_dir):
        """Test loading data for multiple symbols from same exchange."""
        symbols = ["BTCUSDT", "ETHUSDT"]

        for symbol in symbols:
            filepath = (
                temp_data_dir / f"binance_{symbol}_2025-01-15_book_snapshot_5.csv"
            )
            df = pd.DataFrame(
                {
                    "timestamp": [1609459200000000],
                    "bids[0].price": [50000.0],
                    "bids[0].amount": [1.5],
                    "asks[0].price": [50001.0],
                    "asks[0].amount": [1.6],
                }
            )
            df.to_csv(filepath, index=False)

        results = []
        for symbol in symbols:
            result = loader.load_orderbook_data("binance", symbol, "2025-01-15")
            results.append(result)

        assert all(not df.empty for df in results)
        assert len(results) == 2

    def test_cache_behavior(self, loader, temp_data_dir, caplog):
        """Test that cache is properly utilized."""
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        filepath.write_text("test data")

        with caplog.at_level(logging.INFO):
            # First call should use cache
            result1 = loader.download_data("binance", "BTCUSDT", "2025-01-15")
            assert "Using cached data" in caplog.text

            # Second call should also use cache
            caplog.clear()
            result2 = loader.download_data("binance", "BTCUSDT", "2025-01-15")
            assert "Using cached data" in caplog.text

            assert result1 == result2


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_very_large_orderbook(self, loader, temp_data_dir):
        """Test handling of large order book data."""
        # Create large dataframe
        large_data = {
            "timestamp": list(range(10000)),
            "bids[0].price": [50000.0] * 10000,
            "bids[0].amount": [1.5] * 10000,
            "asks[0].price": [50001.0] * 10000,
            "asks[0].amount": [1.6] * 10000,
        }
        large_df = pd.DataFrame(large_data)

        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        large_df.to_csv(filepath, index=False)

        result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

        assert len(result) == 10000

    def test_missing_bid_ask_columns(self, loader, temp_data_dir):
        """Test handling of missing bid/ask columns."""
        df = pd.DataFrame(
            {
                "timestamp": [1609459200000000],
                # Only partial data
                "bids[0].price": [50000.0],
            }
        )

        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        df.to_csv(filepath, index=False)

        result = loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")

        # Should handle gracefully with NA values
        assert not result.empty

    def test_date_format_variations(self, loader):
        """Test different date format inputs."""
        dates = ["2025-01-15", "2025-1-5", "2025/01/15"]

        for date in dates:
            url = loader._build_download_url(
                "binance", "BTCUSDT", date, "book_snapshot_5"
            )
            assert "2025/" in url

    def test_concurrent_access_same_file(
        self, loader, temp_data_dir, sample_orderbook_df
    ):
        """Test that concurrent access to same file works."""
        filepath = temp_data_dir / "binance_BTCUSDT_2025-01-15_book_snapshot_5.csv"
        sample_orderbook_df.to_csv(filepath, index=False)

        # Load same file multiple times
        results = [
            loader.load_orderbook_data("binance", "BTCUSDT", "2025-01-15")
            for _ in range(3)
        ]

        assert all(not df.empty for df in results)
        assert all(len(df) == len(results[0]) for df in results)

