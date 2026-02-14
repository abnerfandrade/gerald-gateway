from datetime import date
from calendar import monthrange


def add_months(d: date, months: int) -> date:
    """
    Add months to a date, preserving the day or using the last day of the month if needed.

    Args:
        d: The starting date.
        months: Number of months to add (can be negative).

    Returns:
        A new date object with the months added.
    """
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, monthrange(year, month)[1])

    return date(year, month, day)
