"""
Calendar Tool — date queries, day lookup, days until/since, month view.
"""
import calendar
import datetime
from tools.base_tool import BaseTool


def _parse_date(date_str: str):
    """Try to parse a date string in various formats."""
    formats = [
        "%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y",
        "%d %B %Y", "%B %d %Y", "%B %d, %Y",
        "%d %b %Y", "%b %d %Y", "%b %d, %Y",
    ]
    for fmt in formats:
        try:
            return datetime.datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


class CalendarTool(BaseTool):
    name = "calendar"
    description = (
        "Answers calendar and date questions. Use for: today's date, "
        "what day of the week a date is, how many days until/since a date, "
        "showing a monthly calendar, checking if a year is a leap year, "
        "what week number it is, or date arithmetic."
    )
    examples = [
        "what is today's date",
        "what day is Christmas 2026",
        "how many days until New Year",
        "show me the calendar for April 2026",
        "is 2024 a leap year",
        "what week number is it",
        "how many days since January 1st",
        "what day of the week is March 21 2026",
    ]
    args_schema = {
        "command": (
            "One of: today, day_of_week, days_until, days_since, "
            "month_view, leap_year, week_number"
        ),
        "date": "Target date string, e.g. '2026-12-25' or 'December 25 2026' (if needed)",
        "year": "Year (integer) for leap_year or month_view (if needed)",
        "month": "Month (1-12) for month_view (if needed)",
    }

    def run(self, args: dict) -> str:
        command = args.get("command", "today").lower().strip()
        today = datetime.date.today()

        if command == "today":
            return (
                f"Today is {today.strftime('%A, %B %d, %Y')} "
                f"(Week {today.isocalendar()[1]} of {today.year})"
            )

        elif command == "week_number":
            week = today.isocalendar()[1]
            return f"It is week {week} of {today.year}."

        elif command == "day_of_week":
            date_str = args.get("date", "")
            target = _parse_date(date_str)
            if not target:
                return f"Could not parse the date '{date_str}'. Please use a format like '2026-12-25'."
            return f"{date_str} falls on a {target.strftime('%A')} ({target.strftime('%B %d, %Y')})."

        elif command == "days_until":
            date_str = args.get("date", "")
            target = _parse_date(date_str)
            if not target:
                return f"Could not parse the date '{date_str}'."
            delta = (target - today).days
            if delta > 0:
                return f"There are {delta} days until {target.strftime('%B %d, %Y')} ({target.strftime('%A')})."
            elif delta == 0:
                return f"{target.strftime('%B %d, %Y')} is TODAY!"
            else:
                return f"{target.strftime('%B %d, %Y')} was {abs(delta)} days ago."

        elif command == "days_since":
            date_str = args.get("date", "")
            target = _parse_date(date_str)
            if not target:
                return f"Could not parse the date '{date_str}'."
            delta = (today - target).days
            if delta >= 0:
                return f"It has been {delta} days since {target.strftime('%B %d, %Y')}."
            else:
                return f"{target.strftime('%B %d, %Y')} is in {abs(delta)} days from now."

        elif command == "month_view":
            year = args.get("year", today.year)
            month = args.get("month", today.month)
            try:
                year = int(year)
                month = int(month)
            except (ValueError, TypeError):
                return "Invalid year or month. Please provide integers."
            cal_str = calendar.month(year, month)
            month_name = calendar.month_name[month]
            return f"Calendar for {month_name} {year}:\n```\n{cal_str}```"

        elif command == "leap_year":
            year = args.get("year", today.year)
            try:
                year = int(year)
            except (ValueError, TypeError):
                return f"Invalid year: {year}"
            is_leap = calendar.isleap(year)
            return f"{year} {'IS' if is_leap else 'is NOT'} a leap year."

        else:
            # Fallback — show today
            return (
                f"Today is {today.strftime('%A, %B %d, %Y')}. "
                f"(Command '{command}' not recognised — showing today's date.)"
            )


if __name__ == "__main__":
    tool = CalendarTool()
    print("Calendar self-test:")
    tests = [
        ({"command": "today"}, "Today is"),
        ({"command": "week_number"}, "week"),
        ({"command": "day_of_week", "date": "2026-12-25"}, "Friday"),
        ({"command": "days_until", "date": "2099-01-01"}, "days until"),
        ({"command": "leap_year", "year": 2024}, "IS"),
        ({"command": "month_view", "year": 2026, "month": 4}, "April 2026"),
    ]
    for args, expected_substr in tests:
        result = tool.run(args)
        ok = expected_substr.lower() in result.lower()
        print(f"  {'✓' if ok else '✗'} {args['command']}: {result[:60]}...")
