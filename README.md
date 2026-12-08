# Personal Budget Manager – Practice 2 (pandas)

This is the second version of my Python budget manager. Practice 1 could add, list, summarise and back up transactions using CSV files. Practice 2 adds pandas analysis so I can check the quality of a CSV, compare monthly spending, see which categories cost the most, filter transactions and export reports.

## Getting started

Requirements: Python 3.10+ and pandas 2.x. From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate          # WSL / Linux / macOS
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python cli.py --help
```

The main command is `cli.py`. The `src/budget_manager/` folder contains the actual Python modules:

- `cli.py`: handles command-line options and shows results.
- `validation.py` and `models.py`: transaction rules and data model.
- `storage.py` and `services.py`: original Practice 1 file handling and calculations.
- `analysis.py`: new pandas loading, validation, grouping, filtering and exporting.
- `tests/`: original and new automated tests.
- `data/`: fictional example CSVs; `exports/`: actual generated example reports.

## Practice 2 commands

Run these from the project folder:

```bash
python cli.py analyze data/sample_transactions.csv
python cli.py analyze data/sample_invalid_transactions.csv
python cli.py analyze data/sample_transactions.csv --month 2026-09
python cli.py analyze data/sample_transactions.csv --category food
python cli.py analyze data/sample_transactions.csv --month 2026-09 --category food
python cli.py analyze data/sample_transactions.csv --month 2026-12
python cli.py export data/sample_transactions.csv --output-dir exports-new
python cli.py --help
```

`exports/` already contains examples generated with the valid sample. The command above uses `exports-new` so it does not overwrite these examples. The exported files are `monthly_summary.csv` and `category_ranking.csv`, and you can open them with Excel or pandas. They include column headers and do not include a DataFrame index.

Filters use valid transactions only. Applying a month and category together selects transactions meeting **both** conditions. The overview, monthly report, ranking and percentage denominators are recalculated using this filtered selection. A filter with no matching data shows an empty result rather than an error.

## Example results

For `data/sample_transactions.csv`, the program reports **36 input rows, 36 valid rows and 0 invalid rows**. The totals are calculated separately for the two currencies:

| Currency | Transactions | Income | Expenses | Balance |
|---|---:|---:|---:|---:|
| EUR | 26 | 6,445.00 | 3,245.00 | 3,200.00 |
| USD | 10 | 3,250.00 | 1,555.00 | 1,695.00 |

For September 2026, EUR income is **2,125.00**, expenses are **1,091.00**, and the balance is **1,034.00**. For October 2026, the EUR balance is **988.00**. No EUR amounts are added to USD amounts.

### Short interpretation

In the sample, EUR housing expenses are **2,400.00**, which is **73.96%** of all EUR expenses (**3,245.00**). November 2026 has the highest EUR monthly balance in this dataset, at **1,178.00**. The figures come from fictional data spanning only three months, so they cannot show long-term spending patterns or real personal finances.

## Rules for data quality

Each transaction has six columns: `id,date,kind,category,amount,currency`.

- IDs follow a format like `T001`, and are kept as text. Duplicate IDs are rejected in the pandas report: **all** rows with the same repeated ID are excluded.
- Dates must be real dates in `YYYY-MM-DD` format.
- Kind is `income` or `expense`. Allowed categories are `entertainment`, `food`, `health`, `housing`, `other`, `salary`, `shopping` and `transport`.
- Amounts must be numbers greater than zero and finite. As in Practice 1, validated amounts are rounded to two decimal places.
- The pandas analysis accepts `EUR`, `USD` and `GBP` without converting between them. The original Practice 1 commands remain EUR-only.
- The CLI reports invalid row numbers, IDs and reasons; it excludes those rows from calculations but **does not change the original CSV**.

The separate invalid sample contains **11 rows**, of which **2 are valid** and **9 are invalid**. It includes a duplicated ID, an impossible date, invalid amounts and missing fields. For example, both rows with ID `T102` are excluded. The summary still works for the valid records.

Category percentage = (category expenses / total expenses **in the same currency after filtering**) × 100. If a currency has no expenses, its category percentage is **N/A**, not zero. Its ranking has no expense categories.

## Practice 1 commands (still available)

```bash
python cli.py add expense 18.50 --category food --date 2026-09-04
python cli.py add income 2000 --category salary --date 2026-09-05
python cli.py list
python cli.py summary
python cli.py backup backups/my-backup.json
python cli.py --file data/sample_transactions.csv --help
```

**Note:** The original Practice 1 `--file` commands expect EUR-only CSVs. The expanded sample now contains USD, so use `analyze` with it instead. For the original commands, the default data file (`data/transactions.csv`) starts empty and remains EUR-only.

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite checks the original Practice 1 functions plus normal financial totals, date grouping, currency separation, category percentages, combined filters, invalid rows, duplicate IDs, missing files, empty datasets, exports and read-back, and that original inputs stay unchanged. Tests use temporary files rather than changing the supplied samples.

## Limitations

This is a small student project, not a banking app. It has no exchange rate conversion, undo command or multi-user access. Only EUR, USD and GBP are accepted. Calculations use floating-point amounts rounded to cents, rather than a Decimal accounting engine. Exports refuse to replace existing report files; choose a different output directory if needed. Malformed CSV rows with an unexpected number of fields are rejected as a file-level error.

## Reviewed implementation commit

`REPLACE_WITH_REAL_COMMIT_HASH_AFTER_YOU_COMMIT`

After reviewing the project and committing the implementation, copy the real hash using `git rev-parse HEAD`. Put that hash here in a **second, documentation-only commit** (the exact hash of a commit cannot normally appear inside that same commit's README).
