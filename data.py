"""Read a CSV file with monthly data and explain any problem in plain words."""

from io import BytesIO

import pandas as pd


def read_monthly_csv(contents):
    """Turn the bytes of a CSV file into a monthly series.

    The first column must hold the months and the second column the numbers.
    Raises ValueError with a message for the user if the file can't be used.
    """
    try:
        table = pd.read_csv(
            BytesIO(contents), dtype=str, index_col=False, encoding="utf-8-sig"
        )
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
        raise ValueError("This file can't be read. Is it a CSV file?") from None

    if table.shape[1] < 2:
        raise ValueError("The file needs two columns: the month and the number.")
    if table.empty:
        raise ValueError("The file has column names but no rows.")

    dates = table.iloc[:, 0].str.strip()
    numbers = table.iloc[:, 1].str.replace(",", "").str.strip()

    months = pd.to_datetime(dates, format="ISO8601", errors="coerce")
    values = pd.to_numeric(numbers, errors="coerce")
    values = values.where(values.abs() != float("inf"))

    check_rows(months, dates, "is not a date. Use 2024-01 or 2024-01-31.")
    check_rows(values, numbers, "is not a number.")

    y = pd.Series(
        values.to_numpy(dtype=float),
        index=pd.PeriodIndex(months, freq="M"),
        name=str(table.columns[1]).strip(),
    ).sort_index()

    check_months(y.index)
    return y


def check_rows(converted, original, problem):
    """Raise an error that names the first row that could not be converted."""
    bad = converted.isna()
    if bad.any():
        position = bad.to_numpy().argmax()
        value = original.iloc[position]
        shown = "an empty cell" if pd.isna(value) else f"'{value}'"
        # row 1 of the file holds the column names, so the data starts at row 2
        raise ValueError(f"Row {position + 2}: {shown} {problem}")


def check_months(months):
    """Raise an error if a month appears twice or is missing."""
    if months.has_duplicates:
        month = months[months.duplicated()][0]
        raise ValueError(f"{month} appears more than once. Use one row per month.")

    all_months = pd.period_range(months[0], months[-1], freq="M")
    missing = all_months.difference(months)
    if len(missing):
        raise ValueError(f"{missing[0]} is missing. Every month needs a row.")
