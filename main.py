"""
Main script for cryptocurrency arbitrage detection system
"""

import argparse
import logging
import time

import config
from src.coordinator import start_analyze
from src.helpers.data_loader import download_data
from src.helpers.visualize import create_visualizations

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="Cryptocurrency Arbitrage Detection System"
    )
    parser.add_argument(
        "--download", action="store_true", help="Download data from Tardis.dev"
    )
    parser.add_argument("--analyze", action="store_true", help="Run arbitrage analysis")

    args = parser.parse_args()

    # If no action specified, do both
    if not args.download and not args.analyze:
        args.download = True
        args.analyze = True

    # Download data
    if args.download:
        download_data()

    # Analyze
    if args.analyze:
        s = time.time()
        opportunity_results = start_analyze()

        logger.info(f"################## Analysis took {time.time() - s:.2f} seconds")

        # Create visualizations
        create_visualizations(opportunity_results)

        logger.info("\nAnalysis complete!")
        logger.info(f"Results saved to {config.RESULTS_DIR}")


if __name__ == "__main__":
    main()
