"""How much a late book costs."""

from datetime import date
from decimal import Decimal

FEE_PER_DAY = Decimal("0.50")
MAX_FEE = Decimal("10.00")


def late_fee(due_on: date, returned_on: date) -> Decimal:
    """Return the fee: nothing when on time, then a daily rate up to a maximum."""
    days_late = max((returned_on - due_on).days, 0)
    return min(days_late * FEE_PER_DAY, MAX_FEE)
