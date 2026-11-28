"""
Resolve a spoken due-date phrase into a calendar date.
Pure arithmetic on meeting_date: no clock, no calendar API, no outside call.
Vague periods return None with a note.
"""

import re
from calendar import monthrange
from datetime import date, timedelta

from app.schemas import DateResolverIn, DateResolverOut

# ── Lookup tables and patterns ───────────────────────────────────────────────
WEEKDAYS: dict[str, int] = {
    "monday": 0, "mon": 0,
    "tuesday": 1, "tue": 1, "tues": 1,
    "wednesday": 2, "wed": 2,
    "thursday": 3, "thu": 3, "thur": 3, "thurs": 3,
    "friday": 4, "fri": 4,
    "saturday": 5, "sat": 5,
    "sunday": 6, "sun": 6,
}

MONTHS: dict[str, int] = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

TOKEN_SPLIT_RE = re.compile(r"[a-z0-9]+")
DAY_RE = re.compile(r"(?:[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?")
YEAR_RE = re.compile(r"\d{4}")

IGNORED_WORDS = {"the", "next"}  # filler; "next" only matters in "end of next month"
NO_SUCH_DATE = "That date does not exist."


# ── Small helpers ────────────────────────────────────────────────────────────
def check_month(year: int, month: int) -> int:
    """
    Return the number of days in a month.
    Args:
        - year: Four-digit year.
        - month: Month number, 1 to 12.

    Returns: The last day of the month (28 to 31).

    Raises: calendar.IllegalMonthError: If month is outside 1 to 12.
    """
    last_day = monthrange(year, month)[1]
    return last_day


def get_next_month(year: int, month: int) -> tuple[int, int]:
    """
    Return the year and month that follow the given one.
    Args:
        - year: Four-digit year.
        - month: Month number, 1 to 12.

    Returns: A (year, month) tuple.

    December rolls into January of the next year.
    """
    if month == 12:
        return year + 1, 1
    return year, month + 1


def safe_date(year: int, month: int, day: int) -> date | None:
    """
    Build a date, or return None if it does not exist.
    Args:
        - year, month, day: Date parts.

    Returns: The date, or None for impossible dates such as 30 Feb or 29 Feb in a non-leap year.
    """
    try:
        return date(year, month, day)
    except ValueError:
        return None


def month_lookup(word: str) -> int | None:
    """
    Return the month number for a month name or abbreviation, or None if unknown.

    Args:
        word: One cleaned token (lowercase, no spaces), such as "feb" or "september".

    Returns:
        The month number, 1 to 12, or None if the word is not a month.
    """
    return MONTHS.get(word)


def refuse(note: str) -> DateResolverOut:
    """Return a result with no date and the reason."""
    return DateResolverOut(due_date=None, note=note)


def classify_tokens(tokens: list[str]) -> dict[str, list]:
    """Sort each token into day, year, month, weekday, or unknown."""
    parts: dict[str, list] = {
        "day": [],
        "year": [],
        "month": [],
        "weekday": [],
        "unknown": [],
    }
    for token in tokens:
        if DAY_RE.fullmatch(token):
            parts["day"].append(int(re.sub(r"(st|nd|rd|th)$", "", token)))
        elif YEAR_RE.fullmatch(token):
            parts["year"].append(int(token))
        elif (month := month_lookup(token)) is not None:
            parts["month"].append(month)
        elif (weekday := WEEKDAYS.get(token)) is not None:
            parts["weekday"].append(weekday)
        else:
            parts["unknown"].append(token)
    return parts


# ── One resolver per kind of phrase ──────────────────────────────────────────
def resolve_end_of_month(meeting: date, next_month: bool) -> DateResolverOut:
    """Last day of the meeting's month, or of the month after it."""
    year, month = meeting.year, meeting.month
    if next_month:
        year, month = get_next_month(year, month)
    due = date(year, month, check_month(year, month))
    return DateResolverOut(due_date=due, note="End of month taken from the meeting date.")


def resolve_weekday(meeting: date, weekday: int) -> DateResolverOut:
    """Next given weekday strictly after the meeting (same weekday = +7 days)."""
    days_ahead = (weekday - meeting.weekday()) % 7 or 7
    due = meeting + timedelta(days=days_ahead)
    return DateResolverOut(due_date=due, note="Weekday resolved to the next one after the meeting.")


def resolve_full_date(day: int, month: int, year: int) -> DateResolverOut:
    """Day, month and year all spoken: no assumption, so no note unless the date is impossible."""
    due = safe_date(year, month, day)
    return DateResolverOut(due_date=due, note=None if due else NO_SUCH_DATE)


def resolve_without_year(meeting: date, day: int, month: int) -> DateResolverOut:
    """Meeting's year, or the next year if the date is impossible or already passed."""
    due = safe_date(meeting.year, month, day)
    if due is None or due < meeting:
        due = safe_date(meeting.year + 1, month, day)
    if due is None:
        return refuse(NO_SUCH_DATE)
    return DateResolverOut(due_date=due, note="Year assumed from the meeting date.")


def resolve_day_only(meeting: date, day: int) -> DateResolverOut:
    """Meeting's month, or the next month if the day has already passed."""
    due = safe_date(meeting.year, meeting.month, day)
    if due is None:
        return refuse("That day does not exist in the meeting's month.")
    note = "Month and year assumed from the meeting date."
    if due < meeting:
        year, month = get_next_month(meeting.year, meeting.month)
        due = safe_date(year, month, day)
        if due is None:
            return refuse("That day does not exist in the next month.")
        note = "The day had passed, so next month was used."
    return DateResolverOut(due_date=due, note=note)

# ── Main function ────────────────────────────────────────────────────────────
def date_interpreter(date_: DateResolverIn) -> DateResolverOut:
    """
    Turn a spoken date phrase into a due date, relative to the meeting date.

    Args:
        date_: The phrase as spoken (may be None) and the meeting date.

    Returns:
        DateResolverOut with due_date, or None for a vague or unreadable phrase,
        and a note for every assumption or refusal.
    """
    if date_.date_phrase is None or not date_.date_phrase.strip():
        return refuse("No date mentioned.")

    meeting = date_.meeting_date
    tokens = TOKEN_SPLIT_RE.findall(date_.date_phrase.lower())

    # Whole-phrase kinds first, before the tokens are classified one by one.
    phrase = " ".join(t for t in tokens if t != "the")
    if phrase == "end of month":
        return resolve_end_of_month(meeting, next_month=False)
    if phrase == "end of next month":
        return resolve_end_of_month(meeting, next_month=True)

    parts = classify_tokens([t for t in tokens if t not in IGNORED_WORDS])
    if parts["unknown"]:
        return refuse(f"Could not read the phrase: {', '.join(parts['unknown'])}.")
    if any(len(found) > 1 for found in parts.values()):
        return refuse("The phrase names more than one day, month, year or weekday.")

    if parts["weekday"]:
        if parts["day"] or parts["month"] or parts["year"]:
            return refuse("A weekday cannot be combined with a day, month or year.")
        return resolve_weekday(meeting, parts["weekday"][0])

    if not parts["day"]:
        return refuse("No day given, so no date can be set.")
    day = parts["day"][0]
    month = parts["month"][0] if parts["month"] else None
    year = parts["year"][0] if parts["year"] else None

    if month is None and year is not None:
        return refuse("A year without a month cannot be resolved.")
    if month is not None and year is not None:
        return resolve_full_date(day, month, year)
    if month is not None:
        return resolve_without_year(meeting, day, month)
    return resolve_day_only(meeting, day)
