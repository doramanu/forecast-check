"""Tests for reading CSV files."""

import pytest
from data import read_monthly_csv


def test_reads_months_and_numbers():
    y = read_monthly_csv(b"month,sales\n2024-01,10\n2024-02,0\n2024-03,-5\n")
    assert y.name == "sales"
    assert y.index.astype(str).tolist() == ["2024-01", "2024-02", "2024-03"]
    assert y.tolist() == [10, 0, -5]


def test_sorts_months_and_accepts_full_dates_and_commas():
    y = read_monthly_csv(b'month,sales\n2024-02-29,"1,234"\n2024-01-31,5\n')
    assert y.index.astype(str).tolist() == ["2024-01", "2024-02"]
    assert y.tolist() == [5, 1234]


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (b"", "can't be read"),
        (b"PK\x03\x04\xff\xfe", "can't be read"),
        (b"month,sales\n", "no rows"),
        (b"month\n2024-01\n", "two columns"),
        (b"month,sales\n2024-01,1\nhello,2\n", "Row 3: 'hello' is not a date"),
        (b"month,sales\n01-02-2024,1\n", "is not a date"),
        (b"month,sales\n2024-01,1\n2024-02,abc\n", "Row 3: 'abc' is not a number"),
        (b"month,sales\n2024-01,1\n2024-02,\n", "Row 3: an empty cell"),
        (b"month,sales\n2024-01,inf\n", "is not a number"),
        (b"month,sales\n2024-01,1\n2024-01,2\n", "2024-01 appears more than once"),
        (b"month,sales\n2024-01,1\n2024-03,2\n", "2024-02 is missing"),
    ],
)
def test_bad_files_get_a_clear_message(contents, message):
    with pytest.raises(ValueError, match=message):
        read_monthly_csv(contents)
