# Finance Analyser

Turn JSON exports from your finance tracker into a clean CSV with a tiny, extensible data pipeline.

## 🚀 What You Get

- **Readable pipeline** that separates loading, normalising, and exporting steps.
- **Robust parsing** of the awkward timestamp format used by the exported data.
- **Currency-safe amounts** using `Decimal` so you never fight floating-point drift.
- **CLI entry point** for ad-hoc conversions or automation.

## 🧰 Requirements
- PDF banking statement parsing using [monopoly](https://github.com/benjamin-awd/monopoly/tree/main)
- Python 3.13 or newer (per `pyproject.toml`).
- [uv](https://github.com/astral-sh/uv) for dependency and virtual environment management.
- The default dataset lives in `data/transactions.json`.

## ▶️ Run the Pipeline

1. Install dependencies and create the virtual environment managed by uv:

```bash
uv sync
```

2. Execute the converter inside that environment:

```bash
uv run python main.py
```

This reads `data/transactions.json` and writes `data/transactions.csv`, creating the file if it does not yet exist.

### Custom paths

Point the parser at a different source or destination with command-line flags:

```bash
uv run python main.py --source /path/to/export.json --target /tmp/output.csv
```

## 🧩 How It Works

1. **Load** – Parses the JSON file with `Decimal` coercion to preserve currency precision.
2. **Normalise** – Converts each entry into a `TransactionRecord`, tidies the timestamp, and sorts chronologically.
3. **Export** – Writes a CSV with ISO timestamps plus the original human-readable stamp.

The steps are orchestrated by `finance_analyser.pipeline.DataPipeline`, making it easy to slot in extra transformations later (e.g., filters or analytics).

## 📁 Output Schema

Each CSV row contains:

- `transaction_id`
- `timestamp_iso` – ISO 8601 timestamp derived from the export string.
- `timestamp_human` – The original timestamp text from the JSON.
- `amount` – Rounded to two decimal places.
- `category`
- `note`
- `user`

## ✅ Quality Checks

Run the CLI after changing the parser to ensure the CSV still generates without errors. Add your own unit tests as the pipeline grows.
