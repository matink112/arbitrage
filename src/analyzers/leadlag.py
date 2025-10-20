"""
Lead-lag analysis to determine which exchanges lead price discovery
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd
from scipy.signal import correlate

logger = logging.getLogger(__name__)

# Constants
DEFAULT_MAX_LAG_MS = 5000
MIN_SAMPLES_FOR_CORRELATION = 100
FORWARD_FILL_LIMIT = 5
MAX_LAG_SAMPLES_DIVISOR = 4
MAX_LAG_SAMPLES_DEFAULT = 50


class LeadLagAnalyzer:
    def __init__(self, max_lag_ms: int = DEFAULT_MAX_LAG_MS):
        self.max_lag_ms = max_lag_ms

    def analyze(self, market_data: dict[str, pd.DataFrame], symbol: str) -> dict:
        results = {
            "symbol": symbol,
            "cross_correlations": {},
            "lead_lag_summary": [],
            "price_leadership": {},
        }

        merged_data = self._prepare_data(market_data)

        if merged_data.empty:
            logger.warning(f"No data to analyze for {symbol}")
            return results

        exchanges = list(market_data.keys())
        for i, ex1 in enumerate(exchanges):
            for ex2 in exchanges[i + 1 :]:
                self._process_exchange_pair(merged_data, ex1, ex2, results)

        results["price_leadership"] = self._determine_leadership(
            results["lead_lag_summary"]
        )

        return results

    def _process_exchange_pair(
        self,
        merged_data: pd.DataFrame,
        ex1: str,
        ex2: str,
        results: dict,
    ) -> None:
        corr_result = self._calculate_cross_correlation(merged_data, ex1, ex2)
        if corr_result:
            pair_key = f"{ex1}_{ex2}"
            results["cross_correlations"][pair_key] = corr_result
            results["lead_lag_summary"].append(
                {
                    "exchange_1": ex1,
                    "exchange_2": ex2,
                    "leader": corr_result["leader"],
                    "lag_ms": corr_result["lag_ms"],
                    "correlation": corr_result["max_correlation"],
                }
            )

    @staticmethod
    def _prepare_data(market_data: dict[str, pd.DataFrame]) -> pd.DataFrame:
        processed_frames = [
            LeadLagAnalyzer._process_exchange_data(exchange, df)
            for exchange, df in market_data.items()
            if not df.empty
        ]

        if not processed_frames:
            return pd.DataFrame()

        merged = LeadLagAnalyzer._merge_dataframes(processed_frames)
        return merged.ffill(limit=FORWARD_FILL_LIMIT).dropna().reset_index()

    @staticmethod
    def _process_exchange_data(exchange: str, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["mid_price"] = LeadLagAnalyzer._calculate_mid_price(df)
        df["returns"] = df["mid_price"].pct_change()

        return df.set_index("timestamp").rename(
            columns={
                "mid_price": f"{exchange}_price",
                "returns": f"{exchange}_returns",
            }
        )[[f"{exchange}_price", f"{exchange}_returns"]]

    @staticmethod
    def _calculate_mid_price(df: pd.DataFrame) -> pd.Series:
        return (df["best_bid"] + df["best_ask"]) / 2

    @staticmethod
    def _merge_dataframes(frames: list[pd.DataFrame]) -> pd.DataFrame:
        merged = frames[0]
        for frame in frames[1:]:
            merged = merged.join(frame, how="outer")
        return merged

    @staticmethod
    def _calculate_cross_correlation(
        merged_data: pd.DataFrame, ex1: str, ex2: str
    ) -> Optional[dict]:
        aligned = LeadLagAnalyzer._get_aligned_returns(merged_data, ex1, ex2)

        if len(aligned) < MIN_SAMPLES_FOR_CORRELATION:
            return None

        r1 = aligned[f"{ex1}_returns"].values
        r2 = aligned[f"{ex2}_returns"].values

        correlation = LeadLagAnalyzer._compute_correlation(r1, r2)
        lag_samples, max_corr = LeadLagAnalyzer._find_max_lag(correlation)
        lag_ms = LeadLagAnalyzer._convert_lag_to_ms(
            lag_samples, merged_data["timestamp"]
        )

        return LeadLagAnalyzer._build_correlation_result(
            ex1, ex2, lag_samples, lag_ms, max_corr
        )

    @staticmethod
    def _get_aligned_returns(
        merged_data: pd.DataFrame, ex1: str, ex2: str
    ) -> pd.DataFrame:
        return merged_data[[f"{ex1}_returns", f"{ex2}_returns"]].dropna()

    @staticmethod
    def _compute_correlation(r1: np.ndarray, r2: np.ndarray) -> np.ndarray:
        normalization = np.std(r1) * np.std(r2) * len(r1)
        return correlate(r1, r2, mode="same", method="auto") / normalization

    @staticmethod
    def _find_max_lag(correlation: np.ndarray) -> tuple[int, float]:
        center = len(correlation) // 2
        max_lag_samples = min(
            MAX_LAG_SAMPLES_DEFAULT, len(correlation) // MAX_LAG_SAMPLES_DIVISOR
        )

        search_corr = correlation[center - max_lag_samples : center + max_lag_samples]
        max_idx = np.argmax(np.abs(search_corr))

        return max_idx - max_lag_samples, search_corr[max_idx]

    @staticmethod
    def _convert_lag_to_ms(lag_samples: int, timestamps: pd.Series) -> float:
        avg_time_diff_ms = timestamps.diff().dt.total_seconds().mean() * 1000
        return abs(lag_samples * avg_time_diff_ms)

    @staticmethod
    def _build_correlation_result(
        ex1: str, ex2: str, lag_samples: int, lag_ms: float, max_corr: float
    ) -> dict:
        leader = LeadLagAnalyzer._determine_leader(ex1, ex2, lag_samples)

        return {
            "leader": leader,
            "lag_ms": lag_ms,
            "max_correlation": max_corr,
            "lag_samples": lag_samples,
        }

    @staticmethod
    def _determine_leader(ex1: str, ex2: str, lag_samples: int) -> str:
        if lag_samples < 0:
            return ex1
        elif lag_samples > 0:
            return ex2
        else:
            return "simultaneous"

    @staticmethod
    def _determine_leadership(lead_lag_summary: list[dict]) -> dict:
        if not lead_lag_summary:
            return {}

        leadership_scores = LeadLagAnalyzer._calculate_leadership_scores(
            lead_lag_summary
        )
        LeadLagAnalyzer._compute_averages(leadership_scores)
        ranked = LeadLagAnalyzer._rank_leaders(leadership_scores)

        return {
            "ranked_leaders": [ex for ex, _ in ranked],
            "scores": leadership_scores,
            "primary_leader": ranked[0][0] if ranked else None,
        }

    @staticmethod
    def _calculate_leadership_scores(lead_lag_summary: list[dict]) -> dict:
        scores = {}

        for item in lead_lag_summary:
            leader = item["leader"]
            if leader == "simultaneous":
                continue

            if leader not in scores:
                scores[leader] = {
                    "times_led": 0,
                    "avg_lag_ms": [],
                    "avg_correlation": [],
                }

            scores[leader]["times_led"] += 1
            scores[leader]["avg_lag_ms"].append(item["lag_ms"])
            scores[leader]["avg_correlation"].append(item["correlation"])

        return scores

    @staticmethod
    def _compute_averages(leadership_scores: dict) -> None:
        for exchange in leadership_scores:
            leadership_scores[exchange]["avg_lag_ms"] = np.mean(
                leadership_scores[exchange]["avg_lag_ms"]
            )
            leadership_scores[exchange]["avg_correlation"] = np.mean(
                leadership_scores[exchange]["avg_correlation"]
            )

    @staticmethod
    def _rank_leaders(leadership_scores: dict) -> list[tuple[str, dict]]:
        return sorted(
            leadership_scores.items(),
            key=lambda x: x[1]["times_led"],
            reverse=True,
        )
