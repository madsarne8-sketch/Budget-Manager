# Design decisions – Practice 2

## Data cleaning

Practice 2 reads the CSV as text with pandas so that transaction IDs are not changed (for example, `T001` stays `T001`). The six required columns must be present. Each row is checked against the Practice 1 rules: IDs start with T and contain digits, dates must be real ISO dates, kind must be income/expense, category must be from the allowed list, and amounts must be positive finite numbers. The accepted currencies are now EUR, USD and GBP, but no exchange rates are applied. The program still rounds validated amounts to two decimal places, as in Practice 1.

Invalid rows are reported with their original CSV row number, ID and reasons. They are left in the source file but excluded from the calculations. **Every occurrence of a duplicate ID is excluded**, rather than choosing an arbitrary first or last copy. This prevents double counting even if duplicate entries contain different amounts. Harmless surrounding whitespace and case differences in kind/category/currency are normalised, consistent with the earlier validation function; ambiguous dates and amounts are never guessed.

## Program structure

The existing `cli.py`, `storage.py`, `services.py` and `validation.py` remain in the project for the Practice 1 commands. Practice 2 adds `analysis.py` for importing, checking, filtering, grouping and exporting with pandas. The command-line file only connects user arguments to these functions. This keeps calculations separate from terminal printing and file saving, so the functions can be tested independently.

Pandas derives a `YYYY-MM` column from each validated date, then groups by **year-month and currency** to calculate monthly income, expenses and balance. The expense ranking groups only expense transactions by currency and category. A category's percentage is its expense total divided by **all expenses in that same currency in the selected dataset**, multiplied by 100. When the denominator is zero, the percentage is **N/A**. Filters are applied before reports are calculated, so both totals and percentages update to reflect the selected transactions. EUR and USD are never added together.

## Limitations

The Practice 1 `add`, `list`, `summary` and `backup` commands remain designed around EUR-only personal files; multi-currency reporting belongs to the new `analyze` and `export` commands. Only EUR, USD and GBP are accepted. This small project uses floating-point numbers rounded to two decimals, rather than a full accounting decimal system. It also deliberately refuses to overwrite an existing report export.
