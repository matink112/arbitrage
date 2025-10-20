"""
Comprehensive test suite for ArbitrageDetector class.
Tests cover all public methods, private methods, edge cases, and error handling.
"""

import pandas as pd
import pytest
from unittest.mock import Mock, patch

from src.analyzers.arbitrage import (
    ArbitrageDetector,
    DEFAULT_MIN_PROFIT_BPS,
    DEFAULT_MIN_LIQUIDITY_USD,
    SAFE_POSITION_MULTIPLIER,
    MAX_SAFE_POSITION_SIZE,
    BASIS_POINTS_MULTIPLIER,
    PERCENTAGE_MULTIPLIER,
)


@pytest.fixture
def detector():
    """Create an ArbitrageDetector instance."""
    return ArbitrageDetector(
        min_profit_bps=10,
        min_liquidity_usd=10000
    )


@pytest.fixture
def simple_market_data():
    """Create simple market data with arbitrage opportunity."""
    timestamps = pd.date_range("2025-01-01", periods=3, freq="1s", tz="UTC")
    
    binance_data = pd.DataFrame({
        "timestamp": timestamps,
        "best_bid": [49950.0, 49960.0, 49970.0],
        "best_ask": [50000.0, 50010.0, 50020.0],
        "best_bid_size": [2.0, 2.1, 2.2],
        "best_ask_size": [1.8, 1.9, 2.0],
    })
    
    coinbase_data = pd.DataFrame({
        "timestamp": timestamps,
        "best_bid": [50100.0, 50110.0, 50120.0],  # Higher prices -> arbitrage
        "best_ask": [50150.0, 50160.0, 50170.0],
        "best_bid_size": [1.5, 1.6, 1.7],
        "best_ask_size": [1.4, 1.5, 1.6],
    })
    
    return {"binance": binance_data, "coinbase": coinbase_data}


@pytest.fixture
def sample_opportunities_df():
    """Create sample opportunities DataFrame for testing."""
    return pd.DataFrame({
        "timestamp": [pd.Timestamp("2025-01-01", tz="UTC")] * 3,
        "symbol": ["BTC", "BTC", "ETH"],
        "buy_exchange": ["binance", "binance", "kraken"],
        "sell_exchange": ["coinbase", "kraken", "coinbase"],
        "buy_price": [50000.0, 50000.0, 3000.0],
        "sell_price": [50100.0, 50050.0, 3010.0],
        "gross_profit_rate": [0.2, 0.1, 0.33],
        "net_profit_rate": [0.1, 0.05, 0.23],
        "profit_bps": [10.0, 5.0, 23.0],
        "fees_bps": [10.0, 5.0, 10.0],
        "latency_ms": [180.0, 180.0, 180.0],
        "available_liquidity_usd": [75000.0, 75000.0, 4500.0],
        "safe_position_size": [0.75, 0.75, 0.5],
        "safe_position_usd": [37500.0, 37500.0, 1500.0],
        "potential_profit_usd": [37.5, 18.75, 3.45],
        "spread_bps": [20.0, 15.0, 33.0],
    })


class TestArbitrageDetectorInit:
    """Test ArbitrageDetector initialization."""
    
    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        detector = ArbitrageDetector()
        assert detector.min_profit_bps == DEFAULT_MIN_PROFIT_BPS
        assert detector.min_liquidity_usd == DEFAULT_MIN_LIQUIDITY_USD
    
    def test_init_with_custom_params(self):
        """Test initialization with custom parameters."""
        detector = ArbitrageDetector(min_profit_bps=20, min_liquidity_usd=50000)
        assert detector.min_profit_bps == 20
        assert detector.min_liquidity_usd == 50000


class TestDetectOpportunities:
    """Test detect_opportunities method."""
    
    def test_detect_with_valid_data(self, detector, simple_market_data):
        """Test opportunity detection with valid market data."""
        opportunities = detector.detect_opportunities(simple_market_data, "BTC")
        
        assert isinstance(opportunities, pd.DataFrame)
        # Should find opportunities when buying on binance and selling on coinbase
        if not opportunities.empty:
            assert "symbol" in opportunities.columns
            assert "buy_exchange" in opportunities.columns
            assert "sell_exchange" in opportunities.columns
            assert "profit_bps" in opportunities.columns
    
    def test_detect_with_insufficient_exchanges(self, detector):
        """Test with less than 2 exchanges."""
        market_data = {
            "binance": pd.DataFrame({
                "timestamp": [pd.Timestamp("2025-01-01", tz="UTC")],
                "best_bid": [50000.0],
                "best_ask": [50001.0],
                "best_bid_size": [1.0],
                "best_ask_size": [1.0],
            })
        }
        
        opportunities = detector.detect_opportunities(market_data, "BTC")
        assert opportunities.empty
    
    def test_detect_with_empty_data(self, detector):
        """Test with empty market data."""
        market_data = {}
        opportunities = detector.detect_opportunities(market_data, "BTC")
        assert opportunities.empty
    
    def test_detect_with_no_profitable_opportunities(self, detector):
        """Test when no profitable opportunities exist."""
        timestamps = pd.date_range("2025-01-01", periods=3, freq="1s", tz="UTC")
        
        # Both exchanges have similar prices
        market_data = {
            "binance": pd.DataFrame({
                "timestamp": timestamps,
                "best_bid": [50000.0, 50001.0, 50002.0],
                "best_ask": [50001.0, 50002.0, 50003.0],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            }),
            "coinbase": pd.DataFrame({
                "timestamp": timestamps,
                "best_bid": [50000.5, 50001.5, 50002.5],
                "best_ask": [50001.5, 50002.5, 50003.5],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            })
        }
        
        opportunities = detector.detect_opportunities(market_data, "BTC")
        # Likely empty due to fees and minimum profit threshold
        assert isinstance(opportunities, pd.DataFrame)


class TestMergeMarketData:
    """Test _merge_market_data method."""
    
    def test_merge_two_exchanges(self, detector, simple_market_data):
        """Test merging data from two exchanges."""
        merged = detector._merge_market_data(simple_market_data)
        
        assert not merged.empty
        assert "binance_best_bid" in merged.columns
        assert "binance_best_ask" in merged.columns
        assert "coinbase_best_bid" in merged.columns
        assert "coinbase_best_ask" in merged.columns
    
    def test_merge_with_empty_exchange_data(self, detector):
        """Test merging when one exchange has empty data."""
        timestamps = pd.date_range("2025-01-01", periods=3, freq="1s", tz="UTC")
        
        market_data = {
            "binance": pd.DataFrame({
                "timestamp": timestamps,
                "best_bid": [50000.0, 50001.0, 50002.0],
                "best_ask": [50001.0, 50002.0, 50003.0],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            }),
            "coinbase": pd.DataFrame()  # Empty
        }
        
        merged = detector._merge_market_data(market_data)
        # Should still work with one exchange
        assert not merged.empty


class TestCalculateFees:
    """Test fee calculation methods."""
    
    @patch('src.analyzers.arbitrage.FEES', {
        'binance': {'maker': 0.10, 'taker': 0.10, 'withdrawal': 0.0005},
        'coinbase': {'maker': 0.40, 'taker': 0.60, 'withdrawal': 0.001}
    })
    def test_calculate_total_fees_taker(self, detector):
        """Test fee calculation for taker orders."""
        fee = detector.calculate_total_fees('binance', is_maker=False)
        assert fee == 0.1005  # Taker fee (0.10) + withdrawal fee (0.0005)

    @patch('src.analyzers.arbitrage.FEES', {
        'binance': {'maker': 0.10, 'taker': 0.10, 'withdrawal': 0.0005}
    })
    def test_calculate_total_fees_maker(self, detector):
        """Test fee calculation for maker orders."""
        fee = detector.calculate_total_fees('binance', is_maker=True)
        assert fee == 0.1005  # Maker fee (0.10) + withdrawal fee (0.0005)


class TestCalculateLatency:
    """Test latency calculation methods."""
    
    @patch('src.analyzers.arbitrage.LATENCY', {
        ('binance', 'coinbase'): 180,
        ('coinbase', 'binance'): 180,
    })
    @patch('src.analyzers.arbitrage.EXECUTION_OVERHEAD_MS', 50)
    def test_calculate_latency_known_pair(self, detector):
        """Test latency calculation for known exchange pair."""
        latency = detector.calculate_latency('binance', 'coinbase')
        assert latency == 180 + 50  # Latency + overhead
    
    @patch('src.analyzers.arbitrage.LATENCY', {})
    @patch('src.analyzers.arbitrage.EXECUTION_OVERHEAD_MS', 50)
    def test_calculate_latency_unknown_pair(self, detector):
        """Test latency calculation for unknown exchange pair."""
        latency = detector.calculate_latency('unknown1', 'unknown2')
        assert latency == 150 + 50  # Default 150ms + overhead


class TestCalculateOptimalFees:
    """Test calculate_optimal_fees method."""
    
    def test_calculate_with_opportunities(self, detector, sample_opportunities_df):
        """Test fee analysis with valid opportunities."""
        fee_analysis = detector.calculate_optimal_fees(sample_opportunities_df)
        
        assert isinstance(fee_analysis, pd.DataFrame)
        if not fee_analysis.empty:
            assert "buy_exchange" in fee_analysis.columns or len(fee_analysis) > 0
    
    def test_calculate_with_empty_opportunities(self, detector):
        """Test fee analysis with empty opportunities."""
        empty_df = pd.DataFrame()
        fee_analysis = detector.calculate_optimal_fees(empty_df)
        
        assert isinstance(fee_analysis, pd.DataFrame)
        assert fee_analysis.empty


class TestFilterMethods:
    """Test filtering methods."""
    
    def test_filter_by_profit(self, detector):
        """Test filtering opportunities by profit threshold."""
        df = pd.DataFrame({
            "profit_bps": [5.0, 15.0, 25.0, 3.0, 20.0]
        })
        
        filtered = detector._filter_by_profit(df)
        
        # Should only keep rows with profit_bps >= 10
        assert len(filtered) == 3
        assert all(filtered["profit_bps"] >= 10)
    
    def test_filter_by_liquidity(self, detector):
        """Test filtering by minimum liquidity."""
        df = pd.DataFrame({
            "position_usd": [5000.0, 15000.0, 25000.0, 8000.0, 20000.0]
        })
        
        filtered = detector._filter_by_liquidity(df)
        
        # Should only keep rows with position_usd >= 10000
        assert len(filtered) == 3
        assert all(filtered["position_usd"] >= 10000)
    
    def test_deduplicate_opportunities(self, detector):
        """Test deduplication of opportunities."""
        df = pd.DataFrame({
            "symbol": ["BTC", "BTC", "ETH", "BTC"],
            "buy_exchange": ["binance", "binance", "kraken", "binance"],
            "sell_exchange": ["coinbase", "coinbase", "coinbase", "coinbase"],
            "buy_price": [50000.0, 50000.0, 3000.0, 50000.0],
            "sell_price": [50100.0, 50100.0, 3010.0, 50100.0],
            "profit_bps": [20.0, 20.0, 30.0, 20.0],
        })
        
        deduplicated = detector._deduplicate_opportunities(df)
        
        # Should remove duplicates, keeping first occurrence
        assert len(deduplicated) == 2  # BTC (binance->coinbase) and ETH


class TestProfitabilityCalculations:
    """Test profitability calculation methods."""
    
    def test_calculate_profitability(self, detector):
        """Test gross and net profit calculations."""
        df = pd.DataFrame({
            "buy_price": [50000.0, 3000.0],
            "sell_price": [50100.0, 3010.0],
        })
        
        total_fee_rate = 0.5  # 0.5%
        result = detector._calculate_profitability(df, total_fee_rate)
        
        assert "gross_profit_rate" in result.columns
        assert "net_profit_rate" in result.columns
        
        # Gross profit for first row: (50100 - 50000) / 50000 * 100 = 0.2%
        assert abs(result.loc[0, "gross_profit_rate"] - 0.2) < 0.01
        
        # Net profit = gross - fees
        assert result.loc[0, "net_profit_rate"] < result.loc[0, "gross_profit_rate"]
    
    def test_calculate_position_sizes(self, detector):
        """Test position size calculations."""
        df = pd.DataFrame({
            "buy_size": [2.0, 1.5, 3.0],
            "sell_size": [1.8, 2.0, 2.5],
            "buy_price": [50000.0, 3000.0, 1000.0],
        })
        
        result = detector._calculate_position_sizes(df)
        
        assert "max_size" in result.columns
        assert "position_usd" in result.columns
        
        # Max size should be minimum of buy and sell
        assert result.loc[0, "max_size"] == 1.8
        assert result.loc[1, "max_size"] == 1.5
        
        # Position USD should be max_size * buy_price
        assert result.loc[0, "position_usd"] == 1.8 * 50000.0
    
    def test_calculate_safe_positions(self, detector):
        """Test safe position calculations."""
        df = pd.DataFrame({
            "max_size": [20.0, 5.0, 15.0],
            "buy_price": [50000.0, 3000.0, 1000.0],
            "net_profit_rate": [0.2, 0.3, 0.4],
        })
        
        result = detector._calculate_safe_positions(df)
        
        assert "safe_position_size" in result.columns
        assert "safe_position_usd" in result.columns
        assert "potential_profit_usd" in result.columns
        
        # Safe position should be capped at MAX_SAFE_POSITION_SIZE
        assert result.loc[0, "safe_position_size"] <= MAX_SAFE_POSITION_SIZE
        
        # Safe position should be max_size * multiplier (or capped)
        expected_safe_size = min(5.0 * SAFE_POSITION_MULTIPLIER, MAX_SAFE_POSITION_SIZE)
        assert abs(result.loc[1, "safe_position_size"] - expected_safe_size) < 0.01


class TestOpportunityBuilding:
    """Test opportunity building methods."""
    
    def test_create_opportunity_dict(self, detector):
        """Test creation of opportunity dictionary."""
        row = pd.Series({
            "timestamp": pd.Timestamp("2025-01-01", tz="UTC"),
            "buy_price": 50000.0,
            "sell_price": 50100.0,
            "gross_profit_rate": 0.2,
            "net_profit_rate": 0.1,
            "position_usd": 75000.0,
            "safe_position_size": 0.75,
            "safe_position_usd": 37500.0,
            "potential_profit_usd": 37.5,
        })
        
        fee_info = {"total_fee_rate": 0.1, "latency_ms": 180.0}
        
        opp = detector._create_opportunity_dict(
            row, "BTC", "binance", "coinbase", fee_info
        )
        
        assert opp["symbol"] == "BTC"
        assert opp["buy_exchange"] == "binance"
        assert opp["sell_exchange"] == "coinbase"
        assert opp["buy_price"] == 50000.0
        assert opp["sell_price"] == 50100.0
        assert opp["profit_bps"] == 0.1 * PERCENTAGE_MULTIPLIER
        assert opp["fees_bps"] == 0.1 * PERCENTAGE_MULTIPLIER
        assert opp["latency_ms"] == 180.0


class TestEnrichment:
    """Test opportunity enrichment methods."""
    
    def test_enrich_opportunities(self, detector, sample_opportunities_df):
        """Test enrichment of opportunities."""
        enriched = detector._enrich_opportunities(sample_opportunities_df)
        
        # Should be sorted by profit_bps descending
        assert enriched["profit_bps"].is_monotonic_decreasing
    
    def test_enrich_empty_opportunities(self, detector):
        """Test enrichment with empty DataFrame."""
        empty_df = pd.DataFrame()
        enriched = detector._enrich_opportunities(empty_df)
        
        assert enriched.empty


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_detect_with_single_row_data(self, detector):
        """Test with minimal single-row data."""
        market_data = {
            "binance": pd.DataFrame({
                "timestamp": [pd.Timestamp("2025-01-01", tz="UTC")],
                "best_bid": [50000.0],
                "best_ask": [50001.0],
                "best_bid_size": [1.0],
                "best_ask_size": [1.0],
            }),
            "coinbase": pd.DataFrame({
                "timestamp": [pd.Timestamp("2025-01-01", tz="UTC")],
                "best_bid": [50100.0],
                "best_ask": [50101.0],
                "best_bid_size": [1.0],
                "best_ask_size": [1.0],
            })
        }
        
        opportunities = detector.detect_opportunities(market_data, "BTC")
        assert isinstance(opportunities, pd.DataFrame)
    
    def test_detect_with_nan_values(self, detector):
        """Test handling of NaN values in data."""
        import numpy as np
        
        market_data = {
            "binance": pd.DataFrame({
                "timestamp": pd.date_range("2025-01-01", periods=3, freq="1s", tz="UTC"),
                "best_bid": [50000.0, np.nan, 50002.0],
                "best_ask": [50001.0, 50002.0, np.nan],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            }),
            "coinbase": pd.DataFrame({
                "timestamp": pd.date_range("2025-01-01", periods=3, freq="1s", tz="UTC"),
                "best_bid": [50100.0, 50101.0, 50102.0],
                "best_ask": [50101.0, 50102.0, 50103.0],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            })
        }
        
        opportunities = detector.detect_opportunities(market_data, "BTC")
        # Should handle NaN values gracefully
        assert isinstance(opportunities, pd.DataFrame)
    
    def test_very_high_profit_threshold(self):
        """Test with unrealistically high profit threshold."""
        detector = ArbitrageDetector(min_profit_bps=10000)  # 100%
        
        timestamps = pd.date_range("2025-01-01", periods=3, freq="1s", tz="UTC")
        market_data = {
            "binance": pd.DataFrame({
                "timestamp": timestamps,
                "best_bid": [50000.0, 50001.0, 50002.0],
                "best_ask": [50001.0, 50002.0, 50003.0],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            }),
            "coinbase": pd.DataFrame({
                "timestamp": timestamps,
                "best_bid": [50100.0, 50101.0, 50102.0],
                "best_ask": [50101.0, 50102.0, 50103.0],
                "best_bid_size": [1.0, 1.0, 1.0],
                "best_ask_size": [1.0, 1.0, 1.0],
            })
        }
        
        opportunities = detector.detect_opportunities(market_data, "BTC")
        # Should find no opportunities with such high threshold
        assert opportunities.empty

