# Cryptocurrency Arbitrage & Lead-Lag Analysis

An offline research toolkit to:  
1. Download historical level-2 (book snapshot 5) order book data from [Tardis.dev](https://tardis.dev) for multiple centralized exchanges.  
2. Detect cross-exchange spot/perpetual arbitrage opportunities after fees, latency, and liquidity constraints.  
3. Analyze lead–lag relationships between exchanges via return cross-correlation.  
4. Produce summary statistics and visualizations.

> DISCLAIMER: Educational / research use only. Not trading advice. Real-time execution involves additional risks (latency, slippage, inventory, funding, compliance).

---
## Key Features
- Concurrent historical data download with caching (thread pool)
- Multi-process per-symbol analysis for CPU-bound computations
- Configurable exchange universe & symbol normalization layer
- Fee + withdrawal + latency modeling per exchange pair
- Safe position sizing (caps & multipliers) and liquidity thresholds
- Arbitrage opportunity enrichment (spread bps, fees bps, potential USD profit)
- Fee sustainability analysis (median, p75, p90 spread bps vs current fees)
- Lead–lag analyzer using windowed cross-correlation of returns
- Automatic persistence of CSV (opportunities) & JSON (statistics, lead-lag)
- Visualization suite (profit distribution, pair counts, time-series, liquidity vs profit)

---
## Project Structure (Selected)
```
config.py              # Central configuration & parameters
main.py                # CLI entry point
src/
  coordinator.py       # Orchestrates per-symbol multiprocessing
  analyzers/
    arbitrage.py       # ArbitrageDetector core logic
    leadlag.py         # LeadLagAnalyzer correlation logic
  helpers/
    data_loader.py     # Download + load per-symbol, per-exchange data
    persist.py         # Save CSV/JSON outputs
    visualize.py       # Plot generation
  services/
    tardis.py          # Tardis.dev HTTP + parsing layer
results/               # Generated outputs (CSV/JSON)
results/plots          # Generated .png visualizations
data/                  # Cached raw downloaded order book snapshots
Makefile               # Convenience commands
pyproject.toml         # Dependencies (Python >=3.13)
```

---
## Installation
Python 3.13+ is required (per `pyproject.toml`). If you do not have it: use `pyenv`, `uv`, or system packages.

### Option A: uv (recommended for speed & reproducibility)
```bash
# Ensure uv installed: https://docs.astral.sh/uv/
uv sync     # creates virtual environment and installs dependencies
```

### Option B: pip
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt  # if already exported
# OR build from pyproject:
pip install .
```

### Exporting Requirements (lock snapshot)
```bash
make export-req   # uses uv to produce hashed requirements.txt
```

---
## Quick Start
```bash
# 1. Install deps
uv sync
# 2. Download + analyze in one shot
python main.py            # (defaults to --download --analyze if no flags)
#    OR using Makefile shortcuts
make run
# 3. View outputs
ls results/
ls results/plots/
```

### Separate Phases
```bash
python main.py --download   # only fetch data for configured date/exchanges
python main.py --analyze    # run analysis on already downloaded data
```

### Makefile Targets
```
make sync         # uv sync deps
make download     # python main.py --download
make analyze      # python main.py --analyze
make run          # python main.py (both)
make test         # run pytest (currently minimal)
make clean-result # remove results/
make clean-data   # remove data/
```

---
## Configuration (`config.py`)
Adjust core parameters:
- `EXCHANGES`: Active exchanges subset (default: ["delta", "woo-x", "bitmex", "deribit"]).
- `SYMBOLS_TO_ANALYZE`: Base symbols to process (e.g. `["ETH", "BTC"]`).
- `SYMBOLS` / `SYMBOL_MAPPING`: Exchange-specific symbol normalization.
- `FEES`: Maker, taker, withdrawal percentages per exchange (used as taker + withdrawal sum).
- `LATENCY`: Estimated inter-exchange network latency in milliseconds.
- `EXECUTION_OVERHEAD_MS`: Additional overhead assumption.
- `MIN_PROFIT_THRESHOLD_PCT`: Minimum net profit after fees (0.1% default → 10 bps).
- `MIN_LIQUIDITY_USD`: Minimum USD notional required.
- `ANALYSIS_DATE`: Historical date used for dataset retrieval.
- `DATA_DIR`, `RESULTS_DIR`, `PLOTS_DIR`: Output & cache paths.

Change parameters then rerun analysis. For a broader universe, uncomment the longer `EXCHANGES` list.

---
## Arbitrage Detection Methodology
1. Load per-exchange order book snapshots (best bid/ask + size) for normalized symbol.
2. Merge timestamps across exchange pairs with forward-fill (limited) and drop missing.
3. For each ordered exchange pair (A buy, B sell):
   - Compute gross spread: (sell_price - buy_price)/buy_price.
   - Subtract combined taker + withdrawal fees to get net profit rate.
   - Filter positive net opportunities.
   - Determine maximum tradable size (min of available ask/bid size); compute USD notional.
   - Enforce liquidity threshold (`MIN_LIQUIDITY_USD`).
   - Apply safe sizing: `min(max_size * 0.5, 10)` units.
   - Compute potential USD profit = safe_position_usd * net_profit_rate.
4. Enrich with spread metrics (spread_bps, breakeven_fee_bps) and deduplicate.
5. Filter by minimum profit bps (`MIN_PROFIT_THRESHOLD_PCT * 100`).
6. Aggregate statistics and per exchange-pair fee sustainability metrics (median spread vs fees).

Latency & execution overhead are currently modeled but not yet used to discount potential profits; extension ideas below.

### Fee Analysis
For each pair, we record whether current total fees (buy + sell taker + withdrawal) are below median gross spread → implies persistent structural opportunity potential.

---
## Lead–Lag Analysis Methodology
- Compute mid-price per snapshot: (best_bid + best_ask)/2.
- Convert to returns (pct change).
- Align return series across exchanges; require minimum sample size.
- Use normalized cross-correlation (SciPy) around zero lag (± window) to find maximum absolute correlation and associated lag in samples.
- Convert lag samples → lag milliseconds using average timestamp spacing.
- Determine leader (negative lag ⇒ first exchange leads; positive lag ⇒ second).
- Aggregate leadership counts, average lag, average correlation; rank primary leader.

Results saved as JSON per symbol: `*_lead_lag_analysis.json`.

---
## Outputs (`results/`)
Per symbol (e.g. BTC, ETH):
- `<symbol>_arbitrage_opportunities.csv`  
  Columns include: timestamp, buy/sell exchange, prices, gross/net profit rates, profit_bps, fees_bps, latency_ms, liquidity fields, safe sizing, potential_profit_usd.
- `<symbol>_summary_statistics.json`  
  Keys: total_opportunities, avg_profit_bps, max_profit_bps, avg_duration_ms (if present), total_potential_profit_usd, by_exchange_pair breakdown, fee_analysis.
- `<symbol>_lead_lag_analysis.json`
- Plots in `results/plots/`:  
  `profit_distribution.png`, `opportunities_by_pair.png`, `profit_over_time.png`, `liquidity_vs_profit.png`.

---
## Performance & Concurrency
- Download: ThreadPool (up to 10 concurrent). Cached reuse if file exists.
- Analysis: ProcessPool splits by symbol for parallel CPU work.
- Data cleaning: Forward fill with small limit to prevent stale propagation.

To scale: increase symbol list; ensure memory sufficiency.


---
## Testing
Currently minimal (`tests/`). Add tests like:
- Arbitrage opportunity creation (profit_bps computation)
- Symbol normalization edge cases
- Fee sustainability boundaries
- Lead-lag correlation ranking on synthetic data

Run tests (after adding):
```bash
make test
```

---
## Data Source Attribution
Historical market data provided via [Tardis.dev](https://tardis.dev). Respect their terms of service & rate limits. This project downloads publicly accessible datasets (no API key in code). If authentication becomes required, extend `TardisDataLoader` accordingly.


---
## Roadmap (Suggested)
- Integrate `trades` dataset for microstructure validation.
- Depth-weighted VWAP arbitrage profitability.
- Execution simulator (order queue modeling).
- Real-time streaming + alerting (kafka or websocket adapter).

---
## FAQ
Q: Why Python 3.13?  
A: Project targets latest runtime features and future-proof typing; adapt `pyproject.toml` if you need 3.11/3.12.

Q: Are maker fees considered?  
A: Currently assumes taker + withdrawal; extend `calculate_total_fees` for maker scenarios or netting.

Q: Can I add more exchanges?  
A: Add symbols to `SYMBOLS` and latencies to `LATENCY` pairs; include fees.

Q: What defines a basis point here?  
A: 1 bps = 0.01%. Profit bps stored as `net_profit_rate * 100` (since net_profit_rate already in % units).

