"""Campaign lifecycle from complaint dates.

Stages describe the wave an analyst is looking at on the demo clock.
They are rules over the dates, so the same complaints always get the
same stage.
"""

from __future__ import annotations

from datetime import date, datetime

STAGES = ("EMERGING", "ACTIVE", "RESURGENT", "DORMANT", "DECLINED")


def classify_lifecycle(dates: list[str], as_of: str) -> dict:
    parsed = sorted(_parse(value) for value in dates if value)
    today = _parse(as_of)
    if not parsed:
        return {
            "stage": "DORMANT",
            "reason": "No complaint dates are available for this campaign.",
            "gap_days": 0,
            "newest_age_days": None,
        }

    newest_age = (today - parsed[-1]).days
    oldest_age = (today - parsed[0]).days
    gap_days = 0
    for earlier, later in zip(parsed, parsed[1:]):
        gap_days = max(gap_days, (later - earlier).days)

    if gap_days >= 10 and newest_age <= 14:
        return {
            "stage": "RESURGENT",
            "reason": (
                f"Complaints resumed after a {gap_days}-day gap. "
                f"The newest report is {newest_age} day(s) old."
            ),
            "gap_days": gap_days,
            "newest_age_days": newest_age,
        }
    if newest_age > 30:
        return {
            "stage": "DECLINED",
            "reason": f"The newest complaint is {newest_age} days old, so this wave has fallen quiet.",
            "gap_days": gap_days,
            "newest_age_days": newest_age,
        }
    if newest_age > 14:
        return {
            "stage": "DORMANT",
            "reason": f"Nothing new has arrived for {newest_age} days.",
            "gap_days": gap_days,
            "newest_age_days": newest_age,
        }
    if oldest_age <= 7:
        return {
            "stage": "EMERGING",
            "reason": f"The whole wave started within the last {oldest_age} day(s).",
            "gap_days": gap_days,
            "newest_age_days": newest_age,
        }
    return {
        "stage": "ACTIVE",
        "reason": (
            f"Reports are still arriving. The newest is {newest_age} day(s) old "
            f"and the wave is {oldest_age} days long."
        ),
        "gap_days": gap_days,
        "newest_age_days": newest_age,
    }


def _parse(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()
