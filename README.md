# Cryptocurrency Arbitrage Detection System

## Overview
This system detects arbitrage opportunities across multiple cryptocurrency exchanges using high-frequency market data from Tardis.dev.

## Exchange and Coin Selection

### Exchanges Selected:
1. **Binance** - Largest crypto exchange by volume, high liquidity
2. **Coinbase** - Major US-based exchange, different regulatory environment may cause price discrepancies
3. **Kraken** - European-focused exchange with strong institutional presence

### Coins Selected:
1. **BTC-USD/USDT** - Most liquid pair, baseline for arbitrage analysis
2. **ETH-USD/USDT** - Second most liquid, often shows different patterns than BTC
3. **SOL-USD/USDT** - High volatility altcoin, more prone to arbitrage opportunities

**Justification**: These exchanges represent different geographic regions and regulatory environments, which can lead to price discrepancies. The coin selection ranges from highly liquid (BTC/ETH) to more volatile assets (SOL), providing a spectrum of arbitrage opportunities.

## Data Selection

### Dataset Choice: Level 2 Order Book (book_snapshot_5) + Trades
- **L2 Order Book**: Provides best bid/ask prices with depth, essential for realistic arbitrage calculations
- **Trades**: Confirms actual execution prices and market activity
- **Granularity**: Using book_snapshot_5 (5 depth levels) balances detail with performance

**Why not just trades?** Trades show executed prices but not available liquidity. For arbitrage, we need to know if we can actually execute at the quoted prices.

**Why not full order book?** Full depth is overkill for this analysis; top 5 levels capture most actionable opportunities.

## System Design

### Architecture
```
├── data/                   # Downloaded tardis data
├── src/
│   ├── data_loader.py     # Tardis data fetching and loading
│   ├── arbitrage_detector.py  # Core arbitrage detection logic
│   ├── lead_lag_analyzer.py   # Exchange leadership analysis
│   └── utils.py           # Helper functions
├── tests/                 # Unit tests
├── config.py             # Configuration and constants
├── main.py               # Main execution script
└── requirements.txt      # Dependencies
```

### Key Design Decisions

1. **Time Synchronization**: All timestamps normalized to UTC microseconds
2. **Missing Data Handling**: Forward-fill with max 1-second gap; flag stale quotes
3. **Latency Assumptions**: 
   - Same region: 50-100ms
   - Cross-region: 100-300ms
   - Network + execution: +50ms
4. **Fee Structure**:
   - Maker: 0.02-0.10%
   - Taker: 0.04-0.20%
   - Withdrawal: 0.05-0.15%

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Download data for October 1st, 2025
python main.py --download

# Run arbitrage analysis
python main.py --analyze

# Run with custom time window (first hour only)
python main.py --analyze --start-time "2025-10-01T00:00:00" --duration 3600

# Run tests
pytest tests/
```

## Analysis Questions Answered

### 1. Persistent Arbitrage Opportunities
The system identifies arbitrage opportunities by comparing best bid/ask across exchanges, accounting for:
- Trading fees (maker/taker)
- Withdrawal fees
- Minimum profit threshold (default: 0.1%)

### 2. Profitable Fee Levels
For each opportunity, the system calculates:
- Gross spread
- Net profit after fees
- Breakeven fee rate
- Optimal position size given liquidity

### 3. Latency Tolerance
Analysis includes:
- Price movement during execution window
- Opportunity duration statistics
- Required execution speed for profitability

### 4. Lead-Lag Analysis
Uses cross-correlation and Granger causality to determine:
- Which exchange leads price discovery
- Time lag between exchanges
- Consistency across different assets

## Trading System Design

### Key Considerations for Live Trading

#### 1. Infrastructure
- **Co-location**: Deploy servers close to exchange data centers
- **Low-latency networking**: Direct market access, optimized routing
- **Redundancy**: Multiple connections, fallback systems

#### 2. Risk Management
- **Position limits**: Max exposure per exchange/asset
- **Stop losses**: Automatic exit if prices move against us
- **Counterparty risk**: Monitor exchange health/solvency
- **Withdrawal limits**: Ensure we can rebalance capital

#### 3. Execution Strategy
- **Smart order routing**: Choose maker vs taker based on urgency
- **Partial fills**: Handle incomplete executions
- **Slippage control**: Cancel if prices move beyond threshold
- **Inventory management**: Maintain balanced positions across exchanges

#### 4. Monitoring
- **Real-time P&L**: Track profitability per trade and cumulative
- **Latency monitoring**: Alert if execution times degrade
- **Fee tracking**: Ensure fee assumptions remain valid
- **Anomaly detection**: Flag unusual price movements or execution patterns

#### 5. Regulatory Compliance
- **KYC/AML**: Proper account setup on all exchanges
- **Tax reporting**: Track all transactions for reporting
- **Jurisdictional considerations**: Comply with local regulations

#### 6. Capital Efficiency
- **Hot wallets**: Keep operational capital on exchanges
- **Cold storage**: Secure excess capital offline
- **Rebalancing**: Automated capital movement between exchanges
- **Margin/leverage**: Use where available to improve returns

### System Flow
```
1. Market Data Feed → Normalized Order Books
2. Arbitrage Detection → Opportunity Queue (prioritized by profit)
3. Risk Check → Position limits, exchange health
4. Order Execution → Simultaneous orders on both exchanges
5. Confirmation → Verify fills, update positions
6. Rebalancing → Move funds if needed
```

### Technology Stack (Recommended)
- **Language**: Python (analysis) + C++/Rust (execution)
- **Message Queue**: Redis/ZeroMQ for inter-process communication
- **Database**: TimescaleDB for time-series data
- **Monitoring**: Prometheus + Grafana
- **Alerting**: PagerDuty for critical issues

## Results

Results are saved to:
- `results/arbitrage_opportunities.csv` - All detected opportunities
- `results/summary_statistics.json` - Aggregate metrics
- `results/lead_lag_analysis.json` - Leadership analysis
- `results/plots/` - Visualization of key findings

## Limitations

1. **Historical Analysis**: Past arbitrage opportunities may not persist in live markets
2. **Execution Assumptions**: Simplified model; real execution is more complex
3. **Market Impact**: Not modeling our own impact on prices
4. **API Limits**: Tardis free tier may have rate limits
5. **Sample Period**: October 1st may not be representative of typical market conditions

## Future Enhancements

1. **Triangular Arbitrage**: Detect multi-asset opportunities (e.g., BTC→ETH→SOL→BTC)
2. **Statistical Arbitrage**: Mean reversion strategies based on price correlations
3. **Machine Learning**: Predict arbitrage opportunity duration and profitability
4. **Real-time Streaming**: WebSocket connections for live data
5. **Multi-hop Arbitrage**: Routes through intermediate assets for better rates

