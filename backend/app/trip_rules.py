"""Trip-domain validity rules: what makes a trip's route, dates, and traveler valid.

These are the business rules, kept in one module so a trip created through a DTO and a trip
patched through the repository are judged by the same rule. The Pydantic DTOs in ``schemas.py``
wire these into field/model validators (Pydantic needs them inline to shape the OpenAPI schema);
the repository calls the same functions directly. Neither restates the rule.
"""

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

# Airport codes are 3-letter uppercase IATA codes, the same rule the flight-search service and the
# frontend Questionnaire enforce, applied here so the API is never weaker than the client.
IATA_CODE_PATTERN = re.compile(r"^[A-Z]{3}$")

# Traveler-age bounds mirror the frontend Questionnaire (min 0, max 130): the backend must not
# accept an age the client would have rejected, or the two validation layers disagree.
MIN_TRAVELER_AGE = 0
MAX_TRAVELER_AGE = 130

# Fields that must never be absent on a persisted trip; a PATCH may not clear any of them to null
# (return_date stays legitimately nullable and is deliberately excluded).
REQUIRED_TRIP_FIELDS = (
    "origin",
    "destination",
    "destination_airport",
    "depart_date",
    "age",
    "fitness_level",
)


def validate_trip_dates(depart_date: str, return_date: str | None) -> None:
    """Shared by TripRequestCreate and the trip-update repository path, so a PATCH that only
    changes one of the two dates is checked against the same rule as trip creation. The
    "not in the past" clock is the demo's business timezone (America/Los_Angeles), not the
    server's, so a trip booked for today isn't rejected by a server running ahead in UTC."""
    if date.fromisoformat(depart_date) < datetime.now(ZoneInfo("America/Los_Angeles")).date():
        raise ValueError(f"depart_date {depart_date} is in the past.")
    if return_date is not None and date.fromisoformat(return_date) < date.fromisoformat(
        depart_date
    ):
        raise ValueError(f"return_date {return_date} is before depart_date {depart_date}.")


def validate_iata_code(value: str, field_name: str | None) -> str:
    if not IATA_CODE_PATTERN.match(value):
        raise ValueError(
            f"{field_name} must be a 3-letter uppercase IATA code (e.g. JFK), got {value!r}"
        )
    return value


def validate_traveler_age(value: int) -> int:
    if not MIN_TRAVELER_AGE <= value <= MAX_TRAVELER_AGE:
        raise ValueError(
            f"age must be between {MIN_TRAVELER_AGE} and {MAX_TRAVELER_AGE}, got {value}"
        )
    return value
