from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path

from src.finance_analyser.pipeline import build_transactions_pipeline


def parse_args() -> ArgumentParser:
    parser = ArgumentParser(description="Convert transaction JSON exports into CSV format.")
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("data/transactions.json"),
        help="Path to the input JSON file exported from the finance tracker.",
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=Path("data/transactions.csv"),
        help="Destination CSV file for the normalised transactions.",
    )
    return parser


def main() -> None:
    parser = parse_args()
    args = parser.parse_args()

    pipeline = build_transactions_pipeline(args.source, args.target)
    output_path = pipeline.run()

    print(f"CSV export complete: {output_path}")


if __name__ == "__main__":
    main()
