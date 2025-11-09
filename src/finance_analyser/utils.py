
from datetime import datetime


Months: list[str] = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

def year_month_from_date(date: str | datetime) -> tuple[str, str, int, int]:
    """Extract year and month from a date string or datetime object."""
    if isinstance(date, datetime):
        year = date.year
        month = date.month
    elif isinstance(date, str):
        try:
            year_str, month_str, _ = date.split("-")
            year = int(year_str)
            month = int(month_str)
            if month < 1 or month > 12:
                raise ValueError
        except ValueError:
            raise ValueError(f"Invalid date string format: {date}. Expected 'YYYY-MM-DD'.")
    else:
        raise TypeError("Date must be a string in 'YYYY-MM-DD' format or a datetime object.")
    return str(year), f"{month:02d}-{Months[month - 1][:3]}", year, month
