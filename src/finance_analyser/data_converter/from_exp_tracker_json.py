from datetime import datetime
import os
from pathlib import Path
import traceback
from ..log import get_logger
from monopoly.statements.transaction import Transaction
from src.finance_analyser.utils import year_month_from_date

from .data_model import UnifiedTransaction

logger = get_logger("from_exp_tracker_json")

def _parse_timestamp(transaction_id: str, stamp: str) -> datetime:
        cleaned = stamp.replace("\u202f", " ")
        try:
            return datetime.strptime(cleaned, "%d %b %Y at %I:%M %p")
        except ValueError as exc:
            raise ValueError(f"Transaction {transaction_id} has an invalid timestamp: {stamp}") from exc

def load_transactions(
        file_path: Path, 
        invert_polarity: bool = False,
        limit: tuple[int, int] | None = None, # exclusive
        ) -> tuple[list[UnifiedTransaction], dict]:
    """
    Load transactions from a JSON file exported from expense tracker.

    Args:
        file_path: Path to the JSON file.
        invert_polarity: If True, inverts the polarity of amounts (useful for certain export formats).
        month_limit: tuple of (year, month) to limit processing to transactions before this month (exclusive).
    """

    import json
    year_limit, month_limit = limit if limit else (9999, 13)
    if not file_path.exists():
        raise FileNotFoundError(f"Transactions file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as fp:
        raw_transactions = json.load(fp)

    transactions = []
    unprocessed = {}
    for id, transaction in raw_transactions.items():
        try:
            timestamp_str: str = transaction.get("stamp", "")
            timestamp: datetime = _parse_timestamp(id, timestamp_str)

            year, month = timestamp.year, timestamp.month
            if year > year_limit or (year == year_limit and month >= month_limit):
                unprocessed[id] = transaction
                continue

            description: str = transaction.get("note", "")
            amount: float = float(transaction["am"])
            if invert_polarity:
                polarity = "DR" if amount >= 0 else "CR"
            else:
                polarity = "CR" if amount >= 0 else "DR"
            category: str = transaction.get("cat", "")

            transaction = UnifiedTransaction(
                description=description,
                amount=amount,
                balance=None,
                transaction_date=timestamp.date().isoformat(),
                polarity=polarity,
                timestamp=timestamp,
                category=category,
            )
        except Exception as e:
            logger.warning("Skipping invalid transaction %s: %s", id, traceback.format_exc())
            continue

        transactions.append(transaction)

    return transactions, unprocessed

def split_transactions_by_month(transactions: list[UnifiedTransaction]) -> dict[tuple[str, str], list[UnifiedTransaction]]:
    """Split transactions into a dictionary keyed by month in 'YYYY-MM' format."""
    monthly_transactions: dict[tuple[str, str], list[UnifiedTransaction]] = {}

    for transaction in transactions:
        year_month_key = year_month_from_date(transaction.date)
        if year_month_key not in monthly_transactions:
            monthly_transactions[year_month_key] = []
        monthly_transactions[year_month_key].append(transaction)

    return monthly_transactions

def track_monthly_balances(monthly_transactions: list[UnifiedTransaction]) -> list[UnifiedTransaction]:
    """
    Track monthly balances from a list of transactions.
    Assumes all transactions in the list belong to the same month.
    """
    if not monthly_transactions:
        return []

    sorted_transactions: list[UnifiedTransaction] = sorted(monthly_transactions, key=lambda tx: tx.timestamp)
    current_balance = 0.0

    for tx in sorted_transactions:
        current_balance += tx.amount
        current_balance = round(current_balance, 2)
        tx.balance = current_balance

    return sorted_transactions


def parse_estatements(
    input_directory: str, 
    save_output: bool = False,
    output_directory: str | None = None,
    month_limit: tuple[int, int] | None = None, # exlusive
    save_unprocessed: bool = True,
) -> list[Transaction]:
    """
    Extract data from the exported `transactions.json` in the specified input directory
    and save the processed CSV files to the output directory.
    month_limit: tuple of (year, month) to limit processing to transactions before this month (exclusive).
    """

    if save_unprocessed:
        import shutil
        import json

    input_directory_path = Path(input_directory).resolve()
    if not input_directory_path.is_dir():
        raise NotADirectoryError(f"Input directory does not exist: {input_directory}")

    all_imported_transactions = []

    for file_name in os.listdir(input_directory):
        if file_name.endswith(".json"):
            file_path = os.path.join(input_directory, file_name)
            transactions, unprocessed = load_transactions(
                Path(file_path), 
                invert_polarity=True,
                limit=month_limit,
            )
            logger.info("Imported %d transactions from %s (%d remaining)", len(transactions), file_name, len(unprocessed))
            # backup the original file and write unprocessed transactions back
            if save_unprocessed and unprocessed:
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                shutil.copy(file_path, f"{file_path}{timestamp}.bak")
                with open(file_path, "w", encoding="utf-8") as fp:
                    json.dump(unprocessed, fp, ensure_ascii=False, indent=4)
            all_imported_transactions.extend(transactions)


    # Split transactions by month and save to CSV files
    monthly_transactions = split_transactions_by_month(all_imported_transactions)

    all_transactions: list[UnifiedTransaction] = []
    for (year_str, month_str, year, month), transactions in monthly_transactions.items():
        if year > month_limit[0] or (year == month_limit[0] and month >= month_limit[1]):
            continue
        transactions = track_monthly_balances(transactions)
        all_transactions.extend(transactions)
        logger.info("Parsed %d transactions for %s-%s", len(transactions), year_str, month_str)

        if save_output and output_directory:
            output_directory_path = Path(output_directory).resolve()
            sub_output_dir = output_directory_path / year_str / month_str
            sub_output_dir.mkdir(parents=True, exist_ok=True)

            output_file_path = sub_output_dir / f"expenses_tracker_export_{year}_{month}.csv"
            UnifiedTransaction.write_to_csv(transactions, str(output_file_path))
            logger.info("Processed file saved to: %s", output_file_path.name)

    return all_transactions

def format_json_files(input_directory: str) -> None:
    """
    Extract data from the exported `transactions.json` in the specified input directory
    and save the processed CSV files to the output directory.
    month_limit: tuple of (year, month) to limit processing to transactions before this month (exclusive).
    """

    import shutil
    import json

    input_directory_path = Path(input_directory).resolve()
    if not input_directory_path.is_dir():
        raise NotADirectoryError(f"Input directory does not exist: {input_directory}")

    for file_name in os.listdir(input_directory):
        if file_name.endswith(".json"):
            file_path = os.path.join(input_directory, file_name)
            _, unprocessed = load_transactions(
                Path(file_path), 
                invert_polarity=True,
                limit=(-1, -1), # rewrite 
            )
            logger.info("Rewriting JSON for %s (%d transactions)", file_name, len(unprocessed))
            # backup the original file and write unprocessed transactions back
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            shutil.copy(file_path, f"{file_path}{timestamp}.bak")
            with open(file_path, "w", encoding="utf-8") as fp:
                json.dump(unprocessed, fp, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    parse_estatements(
        input_directory="data/expenses_tracker",
        save_output=True,
        output_directory="data/raw_records",
        month_limit=(2025, 11),
    )

    # format_json_files(
    #     input_directory="data/expenses_tracker",
    # )
