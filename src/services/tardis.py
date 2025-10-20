import gzip
import logging
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from tqdm import tqdm

import config

logger = logging.getLogger(__name__)


# Constants
ORDERBOOK_DEPTH = 5
DATA_TYPE_BOOK_SNAPSHOT = "book_snapshot_5"
DOWNLOAD_CHUNK_SIZE = 8192
REQUEST_TIMEOUT_SECONDS = 30


class TardisDataLoader:
    """Loader for Tardis.dev"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.base_url = config.TARDIS_BASE_URL
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def download_data(
        self,
        exchange: str,
        symbol: str,
        date: str,
        data_type: str = DATA_TYPE_BOOK_SNAPSHOT,
    ) -> Optional[Path]:
        """Download data from Tardis if not already cached."""
        local_file = self._get_local_filepath(exchange, symbol, date, data_type)

        if local_file.exists():
            logger.info(f"Using cached data: {local_file}")
            return local_file

        url = self._build_download_url(exchange, symbol, date, data_type)
        return self._download_and_decompress(url, local_file)

    def load_orderbook_data(
        self,
        exchange: str,
        symbol: str,
        date: str,
    ) -> pd.DataFrame:
        """Load and parse order book snapshot data."""
        local_file = self._get_local_filepath(
            exchange, symbol, date, DATA_TYPE_BOOK_SNAPSHOT
        )

        if not local_file.exists():
            logger.warning(f"Data file not found: {local_file}")
            return pd.DataFrame()

        try:
            df = pd.read_csv(local_file)
            if df.empty:
                return df

            df = self._parse_timestamps(df)
            df = self._normalize_orderbook_columns(df)
            df = self._add_best_level_columns(df)

            logger.info(f"Loaded {len(df)} snapshots for {exchange} {symbol}")
            return df

        except Exception as e:
            logger.error(f"Error loading order book data: {e}")
            return pd.DataFrame()

    def _build_download_url(
        self, exchange: str, symbol: str, date: str, data_type: str
    ) -> str:
        """Construct Tardis dataset URL."""
        dt = pd.to_datetime(date)
        symbol_normalized = symbol.replace("/", "-").upper()
        filename = f"{symbol_normalized}.csv.gz"

        return (
            f"{self.base_url}/{exchange}/{data_type}/"
            f"{dt.year}/{dt.month:02d}/{dt.day:02d}/{filename}"
        )

    def _get_local_filepath(
        self, exchange: str, symbol: str, date: str, data_type: str
    ) -> Path:
        """Get local file path for cached data."""
        symbol_safe = symbol.replace("/", "_").replace("-", "_")
        filename = f"{exchange}_{symbol_safe}_{date}_{data_type}.csv"
        return self.data_dir / filename

    def _download_and_decompress(self, url: str, local_file: Path) -> Optional[Path]:
        """Download compressed file and decompress it."""
        logger.info(f"Downloading: {url}")

        try:
            response = requests.get(url, stream=True, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()

            temp_file = local_file.with_suffix(local_file.suffix + ".gz")
            self._save_with_progress(response, temp_file)
            self._decompress_file(temp_file, local_file)
            temp_file.unlink()

            logger.info(f"Saved to: {local_file}")
            return local_file

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to download {url}: {e}")
            return None

    @staticmethod
    def _save_with_progress(response: requests.Response, output_file: Path) -> None:
        """Save response content with progress bar."""
        total_size = int(response.headers.get("content-length", 0))

        with open(output_file, "wb") as f:
            with tqdm(total=total_size, unit="B", unit_scale=True) as pbar:
                for chunk in response.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                    f.write(chunk)
                    pbar.update(len(chunk))

    @staticmethod
    def _decompress_file(compressed_file: Path, output_file: Path) -> None:
        """Decompress gzip file."""
        logger.info(f"Decompressing {compressed_file}")
        with gzip.open(compressed_file, "rb") as f_in:
            with open(output_file, "wb") as f_out:
                f_out.write(f_in.read())

    @staticmethod
    def _parse_timestamps(df: pd.DataFrame) -> pd.DataFrame:
        """Parse timestamp column to datetime."""
        df["timestamp"] = pd.to_datetime(
            df["timestamp"], unit="us", utc=True, errors="coerce"
        )
        return df

    @staticmethod
    def _normalize_orderbook_columns(df: pd.DataFrame) -> pd.DataFrame:
        """Normalize order book columns from Tardis format."""
        for level in range(ORDERBOOK_DEPTH):
            for side, prefix in [("bids", "bid"), ("asks", "ask")]:
                for metric in ["price", "amount"]:
                    source_col = f"{side}[{level}].{metric}"
                    target_col = f"{prefix}_{level}_{metric}"

                    if source_col in df.columns:
                        df[target_col] = pd.to_numeric(df[source_col], errors="coerce")
                    else:
                        df[target_col] = pd.NA

        return df

    @staticmethod
    def _add_best_level_columns(df: pd.DataFrame) -> pd.DataFrame:
        """Add convenience columns for best bid/ask."""
        df["best_bid"] = df["bid_0_price"]
        df["best_ask"] = df["ask_0_price"]
        df["best_bid_size"] = df["bid_0_amount"]
        df["best_ask_size"] = df["ask_0_amount"]

        return df[
            ["timestamp", "best_bid", "best_ask", "best_bid_size", "best_ask_size"]
        ]
