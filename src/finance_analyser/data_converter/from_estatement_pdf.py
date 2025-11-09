import os
from pathlib import Path

from monopoly.banks import banks
from monopoly.pdf import PdfDocument, PdfParser
from monopoly.pipeline import Pipeline
from monopoly.statements.transaction import Transaction
from .data_model import UnifiedTransaction
from ..utils import year_month_from_date
from ..log import get_logger

logger = get_logger("from_estatement_pdf")

def convert_to_unified(
    transactions: list[Transaction],
) -> list[UnifiedTransaction]:
    """Convert a list of Transaction objects to UnifiedTransaction objects."""
    unified_transactions = []
    for tx in transactions:
        try:
            unified_tx = UnifiedTransaction(
                description=tx.description,
                amount=tx.amount,
                balance=tx.balance,
                transaction_date=tx.date,
                polarity=tx.polarity,
                timestamp=None,
                category="unclassified",
                tags=(),
            )
        except ValueError:
            logger.exception("Skipping invalid transaction %s", tx)
            continue
        unified_transactions.append(unified_tx)
    return unified_transactions

def parse_estatements(
    input_directory: str, 
    save_output: bool = False,
    output_directory: str | None = None, 
) -> list[Transaction]:
    """
    Extract data from e-statements in the specified input directory
    and save the processed CSV files to the output directory.
    """

    input_directory_path = Path(input_directory).resolve()
    if not input_directory_path.is_dir():
        raise NotADirectoryError(f"Input directory does not exist: {input_directory}")

    bank_name = input_directory_path.name
    SUPPORTED_BANKS = {bank.__name__: bank for bank in banks}
    if bank_name not in SUPPORTED_BANKS:
        raise ValueError(
            f"Unsupported bank: {bank_name}. Only supported banks are: {list(SUPPORTED_BANKS.keys())}"
        )
    bank_class = SUPPORTED_BANKS[bank_name]

    all_transactions = []

    for file_name in os.listdir(input_directory):
        if file_name.endswith(".pdf"):
            file_path = os.path.join(input_directory, file_name)
            document = PdfDocument(file_path=file_path)
            parser = PdfParser(bank_class, document)
            pipeline = Pipeline(parser)

            # This runs pdftotext on the PDF and
            # extracts transactions as raw text
            statement = pipeline.extract()

            # Dates are converted into an ISO 8601 date format
            transactions = convert_to_unified(pipeline.transform(statement))
            logger.info("Parsed %d transactions from %s", len(transactions), file_name)
            year_str, month_str, _, _ = year_month_from_date(transactions[-1].date)

            all_transactions.extend(transactions)

            if save_output and output_directory:
                output_directory_path = Path(output_directory).resolve()
                sub_output_dir = output_directory_path / year_str / month_str
                sub_output_dir.mkdir(parents=True, exist_ok=True)

                output_file_path = sub_output_dir / f"estatement_export_{year_str}_{month_str}.csv"
                UnifiedTransaction.write_to_csv(transactions, str(output_file_path))
                logger.info("Processed file saved to: %s", output_file_path.name)

    return all_transactions


if __name__ == "__main__":
    parse_estatements(
        input_directory="data/e-statements/Uob",
        save_output=True,
        output_directory="data/raw_records",
    )
