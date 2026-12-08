"""Pandas analysis of CSV transactions, with non-destructive validation."""
import csv
from dataclasses import dataclass
from datetime import date
from math import isfinite
from pathlib import Path
import re

import pandas as pd

from .storage import FIELDS
from .validation import CATEGORIES, validate_transaction


@dataclass
class ValidatedData:
    valid: pd.DataFrame
    invalid: list[dict]
    total: int


def empty_transactions():
    return pd.DataFrame(columns=FIELDS)


def load_and_validate(source):
    """Use pandas for input; collect all row errors and exclude every duplicate ID."""
    source = Path(source)
    if not source.is_file():
        raise ValueError(f"Input file not found: {source}")
    try:
        # Check row widths before pandas reads them (avoids quietly lost columns).
        with source.open(newline="", encoding="utf-8-sig") as handle:
            rows = csv.reader(handle, strict=True)
            header = next(rows, [])
            if not header:
                raise ValueError("Input CSV is empty; it needs the six column headers")
            for number, row in enumerate(rows, start=2):
                if len(row) != len(header):
                    raise ValueError(f"Row {number}: expected {len(header)} CSV fields, found {len(row)}")
        frame = pd.read_csv(source, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except (OSError, UnicodeError, csv.Error, pd.errors.ParserError) as error:
        raise ValueError(f"Cannot read CSV {source}: {error}") from None
    missing = [field for field in FIELDS if field not in frame.columns]
    if missing:
        raise ValueError("Missing required CSV columns: " + ", ".join(missing))
    if len(frame.columns) != len(FIELDS) or frame.columns.duplicated().any():
        raise ValueError("CSV must contain exactly the six required columns without duplicates")
    if frame.empty:
        return ValidatedData(empty_transactions(), [], 0)

    ids = frame["id"].astype(str).str.strip()
    duplicated = ids.ne("") & ids.duplicated(keep=False)
    valid, invalid = [], []
    for position, (_, series) in enumerate(frame.iterrows()):
        record = series.to_dict()
        problems = []
        if duplicated.iloc[position]:
            problems.append("duplicate transaction ID (all rows with this ID excluded)")
        # Validate each field separately to report multiple problems per row.
        tid = str(record["id"]).strip()
        if not re.fullmatch(r"T[0-9]+", tid):
            problems.append("id must have the format T001")
        day = str(record["date"]).strip()
        try:
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError
        except ValueError:
            problems.append("date must be a real date in YYYY-MM-DD format")
        if str(record["kind"]).strip().lower() not in {"expense", "income"}:
            problems.append("kind must be expense or income")
        if str(record["category"]).strip().lower() not in CATEGORIES:
            problems.append("unknown or missing category")
        try:
            amount = float(record["amount"])
            if not isfinite(amount) or amount <= 0:
                problems.append("amount must be finite and greater than 0")
        except (ValueError, TypeError):
            problems.append("amount must be numeric")
        if str(record["currency"]).strip().upper() not in {"EUR", "USD", "GBP"}:
            problems.append("currency must be EUR, USD or GBP")
        if not problems:
            try:
                valid.append(validate_transaction(record))
            except ValueError as error:
                problems.append(str(error))
        if problems:
            invalid.append({"row": position + 2, "id": tid, "reasons": "; ".join(problems)})
    clean = pd.DataFrame(valid, columns=FIELDS)
    if not clean.empty:
        clean["amount"] = pd.to_numeric(clean["amount"])
    return ValidatedData(clean, invalid, len(frame))


def filter_valid(frame, month=None, category=None):
    if month is not None:
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
            raise ValueError("Month must be YYYY-MM with a real month (01-12)")
    if category is not None and category.lower() not in CATEGORIES:
        raise ValueError("Unknown category; choose: " + ", ".join(sorted(CATEGORIES)))
    result = frame.copy()
    if month is not None and not result.empty:
        result = result.loc[pd.to_datetime(result["date"]).dt.to_period("M").astype(str) == month]
    if category is not None and not result.empty:
        result = result.loc[result["category"] == category.lower()]
    return result.copy()


def _totals(frame, keys):
    columns = keys + ["income", "expenses", "balance"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    grouped = frame.assign(
        income=frame["amount"].where(frame["kind"] == "income", 0),
        expenses=frame["amount"].where(frame["kind"] == "expense", 0),
    ).groupby(keys, as_index=False)[["income", "expenses"]].sum()
    grouped["balance"] = grouped["income"] - grouped["expenses"]
    return grouped[columns].round({"income": 2, "expenses": 2, "balance": 2})


def overview(frame):
    totals = _totals(frame, ["currency"])
    counts = frame.groupby("currency").size().rename("transactions").reset_index() if not frame.empty else pd.DataFrame(columns=["currency", "transactions"])
    return counts.merge(totals, on="currency").sort_values("currency").reset_index(drop=True)


def monthly_summary(frame):
    if frame.empty:
        return pd.DataFrame(columns=["year_month", "currency", "income", "expenses", "balance"])
    dated = frame.assign(year_month=pd.to_datetime(frame["date"]).dt.to_period("M").astype(str))
    return _totals(dated, ["year_month", "currency"]).sort_values(["year_month", "currency"]).reset_index(drop=True)


def expense_ranking(frame):
    columns = ["currency", "category", "expenses", "percentage"]
    expenses = frame.loc[frame["kind"] == "expense"]
    if expenses.empty:
        # Category share is not defined when there are no expenses.
        return pd.DataFrame(columns=columns)
    rank = expenses.groupby(["currency", "category"], as_index=False)["amount"].sum().rename(columns={"amount": "expenses"})
    denominators = rank.groupby("currency")["expenses"].transform("sum")
    rank["percentage"] = (rank["expenses"] / denominators * 100).round(2)
    rank["expenses"] = rank["expenses"].round(2)
    return rank.sort_values(["currency", "expenses", "category"], ascending=[True, False, True]).reset_index(drop=True)[columns]


def export_reports(frame, source, output_dir):
    """Write new CSV reports, never overwriting the input or an existing report."""
    source = Path(source).resolve()
    directory = Path(output_dir)
    targets = [directory / "monthly_summary.csv", directory / "category_ranking.csv"]
    for target in targets:
        if target.resolve() == source:
            raise ValueError("Export would overwrite the original transaction file")
        if target.exists():
            raise ValueError(f"Export already exists (choose a different directory): {target}")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        monthly_summary(frame).to_csv(targets[0], index=False)
        expense_ranking(frame).to_csv(targets[1], index=False)
    except (OSError, PermissionError) as error:
        raise ValueError(f"Unable to export reports: {error}") from None
    return targets
