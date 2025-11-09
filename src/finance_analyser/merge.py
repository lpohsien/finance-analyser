from heapq import merge
from turtle import save
from .data_converter.data_model import UnifiedTransaction
from .data_converter.from_unified_csv import parse_csv
from .log import get_logger
from pathlib import Path


logger = get_logger("merge")

def _load_transactions(
    input_directory_pathL: Path,
    src_types: list[str],
) -> dict[str, list[UnifiedTransaction]]:
    transactions_by_type: dict[str, list[UnifiedTransaction]] = {src_type: [] for src_type in src_types}

    for src_type in src_types:
        src_dir = input_directory_pathL / src_type
        if not src_dir.is_dir():
            continue

        for csv_file in src_dir.glob(f"{src_type}_*.csv"):
            try:
                transactions = parse_csv(str(csv_file))
                transactions.sort(key=lambda tx: (tx.date, tx.timestamp or ""))
                transactions_by_type[src_type].extend(transactions)
                logger.info("Parsed %d transactions from %s [%s]", len(transactions), csv_file.name, src_type)
            except Exception as e:
                logger.exception(f"Failed to parse CSV file {csv_file}: {e}")
                continue
        
    return transactions_by_type

def merge_transactions_csv(
    input_directory: str,
    year_month: tuple[int, int],
    src_types: list[str] = ["estatement_export", "expense_tracker_export"],
    save_output: bool = True,
    output_directory: str | None = None, 
) -> list[UnifiedTransaction]:
    """
    Merge transactions from multiple CSV files in the input directory.
    Args:
        input_directory (str): Path to the directory containing CSV files.
        src_types (list[str]): List of source types to consider for merging. These should be the file name prefixes.
        year_month (tuple[int, int]): Year and month to filter transactions (not implemented in this version).
        save_output (bool): Whether to save the merged output to a CSV file.
        output_directory (str|None): Directory to save the output CSV file. If None, uses input_directory.
    Returns:
        list[UnifiedTransaction]: Merged list of UnifiedTransaction objects.
    """
    input_directory_path = Path(input_directory).resolve()
    if not input_directory_path.is_dir():
        raise NotADirectoryError(f"Input directory does not exist: {input_directory}")

    transactions_by_type = _load_transactions(input_directory_path, src_types)

    # Sort transactions within each source type by date and timestamp
    for src_type, transactions in transactions_by_type.items():
        logger.info("Total transactions loaded for %s: %d", src_type, len(transactions))
        transactions.sort(key=lambda tx: (tx.date, tx.timestamp or "", tx.amount))

    max_length = max(len(txs) for txs in transactions_by_type.values())
    merged_transactions: list[UnifiedTransaction] = []


    return transactions_by_type

if __name__ == "__main__":
    import sys
    from src.finance_analyser.data_converter.to_unified_csv import write_csv

    if len(sys.argv) < 3:
        print("Usage: python merge.py <input_directory> <output_csv_file>")
        sys.exit(1)

    input_dir = sys.argv[1]
    output_csv = sys.argv[2]

    merged_transactions = merge_transactions_csv(input_dir)
    write_csv(merged_transactions, output_csv)
    print(f"Merged {len(merged_transactions)} transactions into {output_csv}")