# Merge Transactions Specification

## Scope
Implement `merge_transactions_csv` in `src/finance_analyser/merge.py`. The goal is to merge monthly transaction data exported from bank e-statements (`estatement_export_*`) and the manual expense tracker (`expense_tracker_export_*`) into a single list of `UnifiedTransaction` objects, reconcile any differences, and write the merged result back to CSV.

## Source Data
- Both sources live under `data/raw_records/<year>/<month-name>/`.
- Filenames follow `estatement_export_<YYYY>_<MonAbbrev>.csv` and `expenses_tracker_export_<YYYY>_<M>.csv` (note the slight naming difference for the tracker export).
- Each CSV shares the same header layout produced by existing converters: `date,timestamp,description,amount,balance,category,tags`.
- Existing helpers:
  - `parse_csv` in `src/finance_analyser/data_converter/from_unified_csv.py` returns `UnifiedTransaction` instances.
  - `UnifiedTransaction.write_to_csv` in `src/finance_analyser/data_converter/data_model.py` writes unified CSVs.

## Matching Context
- Both exports are month-level views of the same underlying spending activity; every expense logged manually should correspond to a bank posting (though timing, granularity, and formatting differ).
- Expect most entries to match 1:1, but allow for:
  - posting-date shifts (bank shows settlement date; tracker records actual spend date and timestamp)
  - grouped manual entries that the bank splits into multiple postings of the same description/amount pattern
  - identical payment channels where the bank description embeds the spend date (e.g. `Misc DR-Debit Card 07 SEP ...`) while tracker descriptions are free-form notes.
- The reconciliation workflow should treat mismatches as exceptions requiring user input rather than the norm.

## Matching Strategy
1. **Baseline Candidate Pool**
   - Load all `UnifiedTransaction` objects for the requested `year_month` from both source types.
   - Normalise strings (trim whitespace) and convert amounts to floats rounded to 2 decimals for comparison.
   - Respect that bank exports have `timestamp=None` while tracker exports have minute-resolution timestamps.

2. **Primary Match (straight match)**
   - Try to match transactions that share:
     - identical absolute amounts, and
     - matching timestamps when both have them, or identical dates when timestamps are missing.
   - For bank entries lacking timestamps, accept matches where tracker timestamp falls on the same calendar day or where the tracker timestamp day is explicitly encoded in the bank description (see below).

3. **Date Offset Handling**
   - Card transactions can settle days later. Many bank descriptions encode the spend date: e.g. `Misc DR-Debit Card 01 SEP 2068 ...`.
   - Detect a `DD MMM` (optionally `YYYY`) token in the description and treat it as the spend date.
   - Allow matches where tracker `timestamp.date()` equals either the bank `date` or the parsed description date when the amounts align.

4. **Split/Aggregate Handling**
   - When multiple consecutive bank entries on the same posting day share near-identical descriptions (ignoring serial numbers) and sum to one tracker amount, treat them as sub-items of that tracker entry.
   - Split the tracker transaction into individual merged records mirroring the bank sub-entries, each inheriting the tracker timestamp and description (concatenated with the bank descriptor) while distributing the amount according to the bank records.
   - Only perform the split when the tracker amount equals the sum of the grouped bank amounts within ±$0.01.

5. **Fallback Matching**
   - If multiple candidates exist (same amount, nearby dates), prefer the one with:
     1. minimum date difference
     2. highest textual similarity (simple ratio on descriptions is sufficient)
   - Mark anything still unresolved for manual handling.

## Merge Rules
- For matched pairs (including split/aggregate scenarios):
  1. Copy any missing fields from either transaction; bank entries usually provide posting `date`/`amount`, tracker entries provide `timestamp`/`category`.
  2. Concatenate descriptions as `"<tracker description> (<bank descriptor>)"`, stripping duplicated whitespace.
  3. Ignore the original `balance` values from both sources; recompute later.
  4. Preserve `category`/`tags` from tracker when available, otherwise fallback to bank values.
- For split scenarios, clone the tracker data per bank sub-entry before applying the rules above.

## CLI Resolution Flow
- For every unresolved transaction (items left unmatched in either list):
  - Present an interactive prompt offering:
    1. **Force merge**: user selects another transaction to pair; merge using the rules above.
    2. **Keep separate**: accept both entries as-is.
    3. **Delete**: drop the chosen entry.
    4. **Start group**: designate the current `estatement_export` item as the first sub-entry for grouping against the active `expense_tracker_export` transaction.
    5. **Add to group**: append the current `estatement_export` item to the open group (sums will be reconciled when merged).
    6. **Merge group**: confirm the accumulated group matches the fixed tracker transaction; perform the split/merge logic described earlier.
  - The CLI should iterate through unresolved items one at a time until none remain.
  - Reuse any existing CLI helpers in the project if available; otherwise implement a simple text prompt loop.
  - Once a group is started, keep the selected expense-tracker entry locked as the reference while iterating over the remaining bank postings until the user merges or cancels the group.
  - Treat every bank posting included between **Start group** and **Merge group** (inclusive) as sub-entries that must sum to the tracker amount within tolerance.

## Balance Recalculation
- After finalising the merged list for the month, sort by `date`, then by `timestamp` (treating `None` as end-of-day), then by description.
- Starting from a zero balance, cumulatively sum each transaction’s `amount`, round to 2 decimals, and assign to `balance`.
- Ensure the running balance logic matches `track_monthly_balances` in `from_exp_tracker_json.py` for consistency.

## Output
- The function should return the merged `list[UnifiedTransaction]`.
- When `save_output=True`, write the merged transactions to a CSV in the same directory as the inputs using `UnifiedTransaction.write_to_csv`. Suggested filename: `merged_transactions_<YYYY>_<MM>.csv`.
- Honour `output_directory` if provided; otherwise default to the input directory.

## Testing & Validation
- Add automated tests (preferably under `tests/unit/` or `tests/integration/`) covering:
  - straightforward one-to-one matches
  - date-offset matches (description-derived)
  - split/aggregate scenarios
  - CLI resolution behaviour (can be simulated via dependency injection or monkeypatching `input`).
- Verify the merged CSV opens with the same headers and row ordering as existing exports.
