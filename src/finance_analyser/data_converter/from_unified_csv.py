from pathlib import Path

from tomlkit import date
from .data_model import UnifiedTransaction
from ..log import get_logger

logger = get_logger("from_unified_csv")

def parse_csv(file_path: str|Path,) -> list[UnifiedTransaction]:
    """
    Extract data from a unified CSV file of transactions.
    """

    import csv
    transactions: list[UnifiedTransaction] = []
    file_path = Path(file_path).resolve()
    if not file_path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as fp:
        reader = csv.DictReader(fp)
        for row in reader:
            try:
                tx = UnifiedTransaction(
                    transaction_date=row["date"],
                    timestamp=row.get("timestamp") or None,
                    description=row["description"],
                    amount=float(row["amount"]),
                    balance=float(row["balance"]),
                    category=row.get("category") or "unclassified",
                    tags=tuple(tag.strip() for tag in row.get("tags", "").split(",") if tag.strip()),
                )
                transactions.append(tx)
            except Exception as exc:
                logger.error(f"Failed to parse row: {row}. Error: {exc}")
                continue

    return transactions

if __name__ == "__main__":
    transactions = parse_csv(
        file_path="/Users/erwinli/scripts/finance-analyser/data/raw_records/2025/09-Sep/estatement_export_2025_09-Sep.csv",
    )
    print(f"Parsed {len(transactions)} transactions")
    print("First 3 transactions:")
    for tx in transactions[:3]:
        print(f" - {tx}")
    print("Last 3 transactions:")
    for tx in transactions[-3:]:
        print(f" - {tx}")