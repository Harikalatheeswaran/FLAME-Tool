"""Unit tests: plain Python in, plain Python out. No database, no HTTP, no fixtures."""

from datetime import date
from decimal import Decimal

import pytest

from bookshelf.domain.fees import late_fee

DUE = date(2027, 1, 15)


@pytest.mark.parametrize(
    ("returned_on", "expected"),
    [
        pytest.param(date(2027, 1, 10), "0.00", id="early"),
        pytest.param(date(2027, 1, 15), "0.00", id="on the due date"),
        pytest.param(date(2027, 1, 16), "0.50", id="one day late"),
        pytest.param(date(2027, 2, 4), "10.00", id="exactly at the maximum"),
        pytest.param(date(2028, 1, 15), "10.00", id="a year late"),
    ],
)
def test_late_fee(returned_on: date, expected: str) -> None:
    assert late_fee(DUE, returned_on) == Decimal(expected)
