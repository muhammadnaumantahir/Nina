"""Human-friendly timestamps for the conversation list and transcript."""
from __future__ import annotations

from datetime import datetime


def format_when(ts: float, now: datetime | None = None) -> str:
    """'14:05' today, 'Yesterday', weekday within a week, else 'Mar 4' (with year if not this year)."""
    now = now or datetime.now()
    then = datetime.fromtimestamp(ts)
    days = (now.date() - then.date()).days
    if days == 0:
        return then.strftime("%H:%M")
    if days == 1:
        return "Yesterday"
    if 1 < days < 7:
        return then.strftime("%A")
    if then.year == now.year:
        return f"{then.strftime('%b')} {then.day}"
    return f"{then.strftime('%b')} {then.day}, {then.year}"


def format_clock(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%H:%M")


def format_day(ts: float, now: datetime | None = None) -> str:
    """Day-group heading: Today, Yesterday, weekday within a week, else 'Mar 4' (with year if not this year)."""
    now = now or datetime.now()
    then = datetime.fromtimestamp(ts)
    days = (now.date() - then.date()).days
    if days <= 0:
        return "Today"
    if days == 1:
        return "Yesterday"
    if days < 7:
        return then.strftime("%A")
    if then.year == now.year:
        return f"{then.strftime('%B')} {then.day}"
    return f"{then.strftime('%B')} {then.day}, {then.year}"
