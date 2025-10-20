"""
Configuration file for arbitrage detection system
"""

# Exchanges and symbols configuration
# EXCHANGES = ['binance', 'coinbase', 'kraken', 'bybit', 'kucoin', 'okex', 'gate-io', 'huobi', 'bitfinex', 'bitstamp',
#              'gemini', 'deribit', 'bitmex', 'woo-x', 'delta']

EXCHANGES = ["delta", "woo-x", "bitmex", "deribit"]
SYMBOLS_TO_ANALYZE = ["ETH", "BTC"]
# SYMBOLS_TO_ANALYZE = ['BTC', 'ETH', 'SOL', 'XRP']

SYMBOLS = {
    "binance": ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"],
    "coinbase": ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD"],
    "kraken": ["XBT/USD", "ETH/USD", "SOL/USD", "XRP/USD"],
    "bybit": ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"],
    "okex": ["BTC-USDT", "ETH-USDT", "SOL-USDT", "XRP-USDT"],
    "gate-io": ["BTC_USDT", "ETH_USDT", "SOL_USDT", "XRP_USDT"],
    "huobi": ["btcusdt", "ethusdt", "solusdt", "xrpusdt"],
    "kucoin": ["BTC-USDT", "ETH-USDT", "SOL-USDT", "XRP-USDT"],
    "bitfinex": ["BTCUSD", "ETHUSD", "SOLUSD", "XRPUSD"],
    "bitstamp": ["btcusd", "ethusd", "solusd", "xrpusd"],
    "gemini": ["BTCUSD", "ETHUSD", "SOLUSD", "XRPUSD"],
    "deribit": ["BTC-PERPETUAL", "ETH-PERPETUAL"],  # no XRP
    "bitmex": ["XBTUSD", "ETHUSD"],  # no XRP
    "woo-x": ["PERP_BTC_USDT", "PERP_H_USDT", "SPOT_W_USDT"],  # left unchanged
    "hitbtc": ["BTCUSD", "ETHWUSDT", "SOLUSD", "XRPUSD"],
    "delta": ["BTCUSD", "ETHUSD"],
}

# Normalized symbol mapping
SYMBOL_MAPPING = {
    "BTC": [
        "BTCUSDT",  # binance, bybit
        "BTCUSD",  # hitbtc
        "BTC-USD",  # coinbase
        "XBT/USD",  # kraken
        "BTC-USDT",  # okx, kucoin
        "PERP_BTC_USDT",  # gate-io, woo-x
        "btcusdt",  # huobi
        "BTCUSD",  # bitfinex
        "btcusd",  # bitstamp
        "BTCUSD",  # gemini, delta
        "BTC-PERPETUAL",  # deribit
        "XBTUSD",  # bitmex
    ],
    "ETH": [
        "ETHUSDT",  # binance, bybit
        "ETHWUSDT",  # hitbtc
        "ETH-USD",  # coinbase
        "ETH/USD",  # kraken
        "ETH-USDT",  # okx, kucoin
        "PERP_H_USDT",  # gate-io, woo-x
        "ethusdt",  # huobi
        "ETHUSD",  # bitfinex
        "ethusd",  # bitstamp
        "ETHUSD",  # gemini, delta
        "ETH-PERPETUAL",  # deribit
        "ETHUSD",  # bitmex
    ],
    "SOL": [
        "SOLUSDT",  # binance, bybit
        "SOLUSD",  # hitbtc
        "SOL-USD",  # coinbase
        "SOL/USD",  # kraken
        "SOL-USDT",  # okx, kucoin
        "SPOT_W_USDT",  # gate-io, woo-x
        "solusdt",  # huobi
        "SOLUSD",  # bitfinex
        "solusd",  # bitstamp
        "SOLUSD",  # gemini
    ],
    "XRP": [
        "XRPUSDT",  # binance, bybit
        "XRP-USD",  # coinbase
        "XRP/USD",  # kraken
        "XRP-USDT",  # okex, kucoin
        "XRP_USDT",  # gate-io
        "xrpusdt",  # huobi
        "XRPUSD",  # bitfinex
        "xrpusd",  # bitstamp
        "XRPUSD",  # gemini, bitmex, hitbtc
        "XRPUSDQ",  #  delta
        # (deribit not supported)
    ],
}

# Fee structures (in percentage)
FEES = {
    "binance": {"maker": 0.10, "taker": 0.10, "withdrawal": 0.0005},
    "coinbase": {"maker": 0.40, "taker": 0.60, "withdrawal": 0.001},
    "kraken": {"maker": 0.16, "taker": 0.26, "withdrawal": 0.0015},
    "bybit": {"maker": 0.10, "taker": 0.10, "withdrawal": 0.0005},
    "okex": {"maker": 0.08, "taker": 0.10, "withdrawal": 0.0004},
    "gate-io": {"maker": 0.15, "taker": 0.15, "withdrawal": 0.001},
    "huobi": {"maker": 0.20, "taker": 0.20, "withdrawal": 0.0005},
    "kucoin": {"maker": 0.10, "taker": 0.10, "withdrawal": 0.0008},
    "bitfinex": {"maker": 0.10, "taker": 0.20, "withdrawal": 0.0004},
    "bitstamp": {"maker": 0.40, "taker": 0.50, "withdrawal": 0.0005},
    "gemini": {"maker": 0.25, "taker": 0.35, "withdrawal": 0.001},
    "deribit": {"maker": 0.00, "taker": 0.05, "withdrawal": 0.0003},
    "bitmex": {"maker": -0.01, "taker": 0.075, "withdrawal": 0.0005},
    "woo-x": {"maker": 0.00, "taker": 0.03, "withdrawal": 0.0005},
    "hitbtc": {"maker": 0.09, "taker": 0.09, "withdrawal": 0.0006},
    "delta": {"maker": 0.02, "taker": 0.05, "withdrawal": 0.0004},
}

# Latency assumptions (in milliseconds)
LATENCY = {
    # Binance pairs (Asia-Singapore)
    ("binance", "coinbase"): 180,
    ("binance", "kraken"): 220,
    ("binance", "bybit"): 50,
    ("binance", "okex"): 60,
    ("binance", "gate-io"): 70,
    ("binance", "huobi"): 80,
    ("binance", "kucoin"): 90,
    ("binance", "bitfinex"): 200,
    ("binance", "bitstamp"): 210,
    ("binance", "gemini"): 190,
    ("binance", "deribit"): 230,
    ("binance", "bitmex"): 240,
    ("binance", "woo-x"): 55,
    ("binance", "hitbtc"): 210,
    ("binance", "delta"): 65,
    # US exchanges pairs
    ("coinbase", "kraken"): 50,
    ("coinbase", "gemini"): 40,
    ("coinbase", "bitstamp"): 100,
    ("coinbase", "bybit"): 180,
    ("coinbase", "okex"): 170,
    ("coinbase", "gate-io"): 190,
    ("coinbase", "huobi"): 200,
    ("coinbase", "kucoin"): 210,
    ("coinbase", "bitfinex"): 120,
    ("coinbase", "deribit"): 130,
    ("coinbase", "bitmex"): 140,
    ("coinbase", "woo-x"): 185,
    ("coinbase", "hitbtc"): 150,
    ("coinbase", "delta"): 175,
    # Kraken pairs (US-EU)
    ("kraken", "gemini"): 80,
    ("kraken", "bitstamp"): 70,
    ("kraken", "bitfinex"): 90,
    ("kraken", "deribit"): 100,
    ("kraken", "bitmex"): 110,
    ("kraken", "bybit"): 220,
    ("kraken", "okex"): 200,
    ("kraken", "gate-io"): 230,
    ("kraken", "huobi"): 240,
    ("kraken", "kucoin"): 250,
    ("kraken", "woo-x"): 225,
    ("kraken", "hitbtc"): 120,
    ("kraken", "delta"): 215,
    # Asia exchanges pairs
    ("bybit", "okex"): 40,
    ("bybit", "gate-io"): 60,
    ("bybit", "huobi"): 70,
    ("bybit", "kucoin"): 80,
    ("bybit", "bitfinex"): 190,
    ("bybit", "bitstamp"): 200,
    ("bybit", "gemini"): 180,
    ("bybit", "deribit"): 210,
    ("bybit", "bitmex"): 220,
    ("bybit", "woo-x"): 45,
    ("bybit", "hitbtc"): 200,
    ("bybit", "delta"): 50,
    ("okex", "gate-io"): 50,
    ("okex", "huobi"): 60,
    ("okex", "kucoin"): 70,
    ("okex", "bitfinex"): 180,
    ("okex", "bitstamp"): 190,
    ("okex", "gemini"): 170,
    ("okex", "deribit"): 200,
    ("okex", "bitmex"): 210,
    ("okex", "woo-x"): 55,
    ("okex", "hitbtc"): 190,
    ("okex", "delta"): 60,
    ("gate-io", "huobi"): 50,
    ("gate-io", "kucoin"): 60,
    ("gate-io", "bitfinex"): 200,
    ("gate-io", "bitstamp"): 210,
    ("gate-io", "gemini"): 190,
    ("gate-io", "deribit"): 220,
    ("gate-io", "bitmex"): 230,
    ("gate-io", "woo-x"): 65,
    ("gate-io", "hitbtc"): 210,
    ("gate-io", "delta"): 70,
    ("huobi", "kucoin"): 70,
    ("huobi", "bitfinex"): 210,
    ("huobi", "bitstamp"): 220,
    ("huobi", "gemini"): 200,
    ("huobi", "deribit"): 230,
    ("huobi", "bitmex"): 240,
    ("huobi", "woo-x"): 75,
    ("huobi", "hitbtc"): 220,
    ("huobi", "delta"): 80,
    ("kucoin", "bitfinex"): 200,
    ("kucoin", "bitstamp"): 210,
    ("kucoin", "gemini"): 190,
    ("kucoin", "deribit"): 220,
    ("kucoin", "bitmex"): 230,
    ("kucoin", "woo-x"): 85,
    ("kucoin", "hitbtc"): 210,
    ("kucoin", "delta"): 90,
    # EU exchanges pairs
    ("bitfinex", "bitstamp"): 60,
    ("bitfinex", "gemini"): 110,
    ("bitfinex", "deribit"): 80,
    ("bitfinex", "bitmex"): 90,
    ("bitfinex", "woo-x"): 195,
    ("bitfinex", "hitbtc"): 70,
    ("bitfinex", "delta"): 205,
    ("bitstamp", "gemini"): 100,
    ("bitstamp", "deribit"): 70,
    ("bitstamp", "bitmex"): 80,
    ("bitstamp", "woo-x"): 205,
    ("bitstamp", "hitbtc"): 80,
    ("bitstamp", "delta"): 215,
    ("gemini", "deribit"): 120,
    ("gemini", "bitmex"): 130,
    ("gemini", "woo-x"): 185,
    ("gemini", "hitbtc"): 140,
    ("gemini", "delta"): 175,
    ("deribit", "bitmex"): 60,
    ("deribit", "woo-x"): 225,
    ("deribit", "hitbtc"): 90,
    ("deribit", "delta"): 235,
    ("bitmex", "woo-x"): 235,
    ("bitmex", "hitbtc"): 100,
    ("bitmex", "delta"): 245,
    # New exchanges pairs
    ("woo-x", "hitbtc"): 205,
    ("woo-x", "delta"): 60,
    ("hitbtc", "delta"): 215,
}

# Network and execution overhead
EXECUTION_OVERHEAD_MS = 50

# Data quality parameters
MAX_QUOTE_AGE_MS = 1000  # Maximum age before quote considered stale
MIN_LIQUIDITY_USD = 10000  # Minimum liquidity to consider opportunity

# Arbitrage detection parameters
MIN_PROFIT_THRESHOLD_PCT = 0.1  # Minimum profit after fees (0.1%)
MIN_OPPORTUNITY_DURATION_MS = 100  # Minimum duration to be actionable

# Analysis parameters
ANALYSIS_DATE = "2025-10-01"
DEFAULT_DURATION_SECONDS = 3600  # Analyze first hour by default

# Tardis API configuration
TARDIS_BASE_URL = "https://datasets.tardis.dev/v1"
TARDIS_DATA_TYPES = ["book_snapshot_5", "trades"]

# Output paths
DATA_DIR = "data"
RESULTS_DIR = "results"
PLOTS_DIR = "results/plots"
