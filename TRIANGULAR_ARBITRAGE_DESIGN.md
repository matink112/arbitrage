# Triangular Arbitrage Design Document

## Overview
Triangular arbitrage exploits price discrepancies across three assets to generate risk-free profits. For example: BTC → ETH → SOL → BTC.

## Current System Capabilities
The current system detects **bilateral arbitrage** (two-exchange, single-asset opportunities). It does NOT yet detect triangular arbitrage.

## Triangular Arbitrage Detection: Design Proposal

### Types of Triangular Arbitrage

#### 1. Single-Exchange Triangular Arbitrage
Exploit price inefficiencies within one exchange across three trading pairs.

**Example:**
- Exchange: Binance
- Path: USDT → BTC → ETH → USDT
- Trades:
  1. Buy BTC with USDT (BTC/USDT)
  2. Buy ETH with BTC (ETH/BTC)
  3. Sell ETH for USDT (ETH/USDT)

**Profit Condition:**
```
Price_BTC/USDT × Price_ETH/BTC × Price_USDT/ETH > 1 + fees
```

#### 2. Cross-Exchange Triangular Arbitrage
Exploit price differences across multiple exchanges and assets.

**Example:**
- Buy BTC on Binance
- Trade BTC for ETH on Coinbase
- Trade ETH for USD on Kraken
- Compare with direct BTC/USD price

### System Design for Triangular Arbitrage

#### Architecture Components

```python
class TriangularArbitrageDetector:
    """
    Detects triangular arbitrage opportunities across multiple assets
    """
    
    def __init__(self, exchanges, assets, min_profit_bps=10):
        self.exchanges = exchanges
        self.assets = assets
        self.min_profit_bps = min_profit_bps
        self.graph = self._build_trading_graph()
    
    def _build_trading_graph(self):
        """
        Build a graph where:
        - Nodes = (exchange, asset) pairs
        - Edges = trading pairs with exchange rates as weights
        """
        graph = {}
        
        for exchange in self.exchanges:
            for base_asset in self.assets:
                for quote_asset in self.assets:
                    if base_asset != quote_asset:
                        # Check if trading pair exists
                        pair = f"{base_asset}/{quote_asset}"
                        if self._pair_exists(exchange, pair):
                            # Add edge with conversion rate
                            rate = self._get_conversion_rate(exchange, pair)
                            graph[(exchange, base_asset, quote_asset)] = rate
        
        return graph
    
    def detect_cycles(self, start_asset='USD', min_cycle_length=3, max_cycle_length=4):
        """
        Find all profitable cycles in the trading graph using DFS or Bellman-Ford
        """
        cycles = []
        
        # Use modified Bellman-Ford or DFS to find negative cycles
        # (negative = profitable in log space)
        for exchange in self.exchanges:
            found_cycles = self._find_cycles_from_node(
                (exchange, start_asset), 
                min_cycle_length, 
                max_cycle_length
            )
            cycles.extend(found_cycles)
        
        return cycles
    
    def calculate_cycle_profit(self, cycle_path):
        """
        Calculate expected profit for a cycle
        
        Args:
            cycle_path: List of (exchange, asset) tuples representing the path
        
        Returns:
            Net profit after fees and estimated slippage
        """
        # Convert to log space for numerical stability
        log_profit = 0
        
        for i in range(len(cycle_path) - 1):
            ex1, asset1 = cycle_path[i]
            ex2, asset2 = cycle_path[i + 1]
            
            # Get conversion rate (accounting for bid/ask spread)
            rate = self._get_execution_rate(ex1, ex2, asset1, asset2)
            log_profit += np.log(rate)
            
            # Subtract fees
            fee = self._get_trading_fee(ex1, ex2)
            log_profit -= fee
        
        # Convert back from log space
        gross_profit = np.exp(log_profit) - 1
        
        # Account for slippage and transfer costs
        net_profit = gross_profit - self._estimate_slippage(cycle_path)
        
        return net_profit
```

#### Algorithm: Bellman-Ford for Negative Cycles

The key insight is to convert the problem into finding negative cycles in a graph:

1. **Transform rates to log space**: `log(rate)` makes multiplication into addition
2. **Negate the logs**: Now positive arbitrage becomes a negative cycle
3. **Run Bellman-Ford**: Detects negative cycles efficiently

```python
def find_arbitrage_cycles_bellman_ford(graph, start_node):
    """
    Use Bellman-Ford algorithm to detect negative cycles (arbitrage opportunities)
    """
    # Initialize distances
    distance = {node: float('inf') for node in graph.nodes}
    distance[start_node] = 0
    predecessor = {node: None for node in graph.nodes}
    
    # Relax edges V-1 times
    for _ in range(len(graph.nodes) - 1):
        for edge in graph.edges:
            u, v, rate = edge
            # In log space: log(new_rate) = log(old_rate) + log(edge_rate)
            # We negate to find negative cycles
            weight = -np.log(rate)
            
            if distance[u] + weight < distance[v]:
                distance[v] = distance[u] + weight
                predecessor[v] = u
    
    # Check for negative cycles (arbitrage)
    arbitrage_cycles = []
    for edge in graph.edges:
        u, v, rate = edge
        weight = -np.log(rate)
        
        if distance[u] + weight < distance[v]:
            # Found negative cycle - extract it
            cycle = extract_cycle(predecessor, v)
            arbitrage_cycles.append(cycle)
    
    return arbitrage_cycles
```

#### Data Structure Requirements

```python
class AssetGraph:
    """
    Multi-exchange, multi-asset trading graph
    """
    
    def __init__(self):
        self.nodes = {}  # (exchange, asset) -> Node
        self.edges = {}  # (ex1, asset1, ex2, asset2) -> Edge
    
    class Node:
        def __init__(self, exchange, asset):
            self.exchange = exchange
            self.asset = asset
            self.out_edges = []
            self.in_edges = []
    
    class Edge:
        def __init__(self, source, target, pair_data):
            self.source = source  # (exchange, asset)
            self.target = target  # (exchange, asset)
            self.bid = pair_data['bid']
            self.ask = pair_data['ask']
            self.liquidity = pair_data['liquidity']
            self.timestamp = pair_data['timestamp']
        
        def get_conversion_rate(self, direction='forward'):
            """
            Get conversion rate accounting for bid/ask spread
            """
            if direction == 'forward':
                return self.bid  # Selling, so use bid price
            else:
                return 1 / self.ask  # Buying, so use ask price
```

### Implementation Strategy

#### Phase 1: Single-Exchange Triangular Arbitrage
Focus on one exchange to simplify:
- Fewer data feeds to synchronize
- No transfer fees
- Lower latency

**Implementation:**
```python
def detect_single_exchange_triangular(exchange_data, base_asset='USDT'):
    """
    Detect triangular arbitrage on a single exchange
    """
    opportunities = []
    assets = ['BTC', 'ETH', 'SOL']  # Example
    
    for asset1 in assets:
        for asset2 in assets:
            if asset1 == asset2:
                continue
            
            # Check path: base -> asset1 -> asset2 -> base
            pair1 = f"{asset1}/{base_asset}"
            pair2 = f"{asset2}/{asset1}"
            pair3 = f"{base_asset}/{asset2}"
            
            if all(pair in exchange_data for pair in [pair1, pair2, pair3]):
                profit = calculate_triangular_profit(
                    exchange_data[pair1],
                    exchange_data[pair2],
                    exchange_data[pair3]
                )
                
                if profit > min_profit_threshold:
                    opportunities.append({
                        'path': [base_asset, asset1, asset2, base_asset],
                        'profit': profit,
                        'pairs': [pair1, pair2, pair3]
                    })
    
    return opportunities
```

#### Phase 2: Cross-Exchange with Asset Transfers
More complex but potentially more profitable:
- Monitor prices across exchanges
- Account for withdrawal fees and time
- Consider exchange rate differences

**Key Considerations:**
1. **Withdrawal Times**: Some exchanges have delays (hours to days)
2. **Network Fees**: Blockchain transaction costs
3. **Exchange Limits**: Daily withdrawal limits
4. **Regulatory Issues**: Cross-border transfers

### Complexity Analysis

#### Time Complexity
- **Bellman-Ford**: O(V × E) where V = exchanges × assets, E = trading pairs
- **For 3 exchanges, 10 assets**: ~30 nodes, ~270 edges → ~8,100 operations per update

#### Space Complexity
- **Graph storage**: O(E) for edge list representation
- **Distance array**: O(V)
- Total: O(V + E)

### Real-Time Considerations

#### Update Frequency
- Order book updates: 100-1000 Hz
- Graph updates: Every 100ms (reasonable)
- Cycle detection: Run continuously with smart caching

#### Optimization Techniques

1. **Incremental Updates**: Don't rebuild entire graph
   ```python
   def update_edge(self, exchange, pair, new_price):
       edge = self.edges[(exchange, pair)]
       old_rate = edge.rate
       edge.rate = new_price
       
       # Only recheck cycles involving this edge
       affected_cycles = self.cycles_using_edge(edge)
       for cycle in affected_cycles:
           self.revalidate_cycle(cycle)
   ```

2. **Cycle Caching**: Store known profitable cycles
   ```python
   class CycleCache:
       def __init__(self, ttl_ms=1000):
           self.cache = {}
           self.ttl = ttl_ms
       
       def get_profitable_cycles(self):
           current_time = time.time_ns() // 1_000_000
           return [c for c in self.cache.values() 
                   if current_time - c['timestamp'] < self.ttl]
   ```

3. **Parallel Processing**: Check different asset combinations in parallel
   ```python
   from concurrent.futures import ThreadPoolExecutor
   
   with ThreadPoolExecutor(max_workers=4) as executor:
       futures = []
       for base_asset in ['USD', 'USDT', 'BTC']:
           future = executor.submit(detect_cycles, base_asset)
           futures.append(future)
       
       results = [f.result() for f in futures]
   ```

### Risk Management for Triangular Arbitrage

1. **Execution Risk**: Prices change between legs
   - **Solution**: Execute all legs simultaneously using smart routing
   - **Fallback**: Cancel remaining legs if first leg fails

2. **Partial Fills**: Not all orders execute fully
   - **Solution**: Size positions conservatively (50% of available liquidity)
   - **Fallback**: Complete cycle with remaining inventory or exit

3. **Network Latency**: Delays cause price staleness
   - **Solution**: Set maximum age for price data (e.g., 500ms)
   - **Fallback**: Reject opportunities if latency > threshold

4. **Inventory Risk**: Getting stuck with unbalanced positions
   - **Solution**: Maintain position limits per asset
   - **Fallback**: Automated rebalancing to base currency

### Performance Metrics

Track these metrics for triangular arbitrage:

```python
metrics = {
    'opportunities_detected': 0,
    'opportunities_executed': 0,
    'success_rate': 0.0,
    'avg_profit_per_cycle': 0.0,
    'avg_execution_time_ms': 0.0,
    'failures': {
        'price_moved': 0,
        'insufficient_liquidity': 0,
        'partial_fill': 0,
        'timeout': 0
    }
}
```

### Testing Strategy

1. **Unit Tests**: Test cycle detection on known graphs
2. **Simulation**: Replay historical data to find opportunities
3. **Paper Trading**: Execute on fake account to test execution
4. **Gradual Rollout**: Start with small position sizes

### Example: Complete Triangular Arbitrage Flow

```
1. Market Data Arrives:
   - Binance: BTC/USDT = 60,000
   - Binance: ETH/BTC = 0.05
   - Binance: ETH/USDT = 2,950

2. Calculate Implied ETH/USDT:
   - Via BTC: 60,000 × 0.05 = 3,000
   - Direct: 2,950
   - Discrepancy: 50 USDT per ETH (1.7%)

3. Execute Triangular Arbitrage:
   - Start with 100,000 USDT
   - Buy BTC: 100,000 / 60,000 = 1.6667 BTC
   - Buy ETH with BTC: 1.6667 / 0.05 = 33.334 ETH
   - Sell ETH for USDT: 33.334 × 2,950 = 98,335 USDT
   
4. Wait, that's a loss! Check the other direction:
   - Buy ETH: 100,000 / 2,950 = 33.898 ETH
   - Sell ETH for BTC: 33.898 × 0.05 = 1.6949 BTC
   - Sell BTC for USDT: 1.6949 × 60,000 = 101,694 USDT
   - Profit: 1,694 USDT (1.69% gross)
   - Fees (0.3%): 305 USDT
   - Net profit: 1,389 USDT (1.39%)

5. Risk Check:
   - Liquidity sufficient? ✓
   - Prices still valid? ✓
   - Position limits OK? ✓
   - Execute!
```

## Conclusion

The current system provides a solid foundation for bilateral arbitrage. Extending it to triangular arbitrage requires:

1. **Graph-based data structure** for multi-asset relationships
2. **Cycle detection algorithm** (Bellman-Ford recommended)
3. **Multi-leg execution engine** for atomic trades
4. **Enhanced risk management** for complex positions

The complexity increases significantly, but the potential for finding inefficiencies in less-monitored asset combinations makes it worthwhile.

