"""Normalize optional fields without inferring missing values."""

import re
from dataclasses import dataclass
from decimal import Decimal

_EMPLOYMENT = {
    "full time": "full_time",
    "part time": "part_time",
    "contract": "contract",
    "contractor": "contract",
    "freelance": "freelance",
    "internship": "internship",
    "temporary": "temporary",
}
_SENIORITY = {
    "entry": "entry",
    "entry level": "entry",
    "junior": "junior",
    "mid": "mid",
    "mid level": "mid",
    "middle": "mid",
    "senior": "senior",
    "lead": "lead",
    "principal": "principal",
    "executive": "executive",
}
_PERIODS = {
    "hourly": "hour",
    "daily": "day",
    "weekly": "week",
    "monthly": "month",
    "yearly": "year",
    "annual": "year",
}


@dataclass(frozen=True)
class PublishedSalary:
    """A provider-published range with explicit currency and pay interval."""

    minimum: Decimal | None
    maximum: Decimal | None
    currency: str
    period: str


def _label(value: str) -> str:
    return " ".join(
        value.casefold().replace("-", " ").replace("_", " ").split()
    )


def _unique_label(value: object, aliases: dict[str, str]) -> str | None:
    labels = value if isinstance(value, list) else [value]
    matches = {
        aliases[_label(item)]
        for item in labels
        if isinstance(item, str) and _label(item) in aliases
    }
    return next(iter(matches)) if len(matches) == 1 else None


def normalize_employment_type(value: object) -> str | None:
    """Map explicit employment labels and leave ambiguity unknown."""
    return _unique_label(value, _EMPLOYMENT)


def normalize_seniority(value: object) -> str | None:
    """Map explicit seniority labels independently of the listing title."""
    return _unique_label(value, _SENIORITY)


def _amount(value: object) -> Decimal | None:
    if type(value) not in {int, float, Decimal}:
        return None
    amount = Decimal(str(value))
    if not amount.is_finite() or not 0 < amount < Decimal("1e15"):
        return None
    return amount


def normalize_published_salary(
    minimum: object, maximum: object, currency: object, period: object
) -> PublishedSalary | None:
    """Keep positive published bounds only with explicit comparable units."""
    if not isinstance(currency, str) or not re.fullmatch(
        r"[A-Z]{3}", currency.strip().upper()
    ):
        return None
    if not isinstance(period, str) or _label(period) not in _PERIODS:
        return None
    lower, upper = _amount(minimum), _amount(maximum)
    if lower is None and upper is None:
        return None
    if lower is not None and upper is not None and lower > upper:
        return None
    return PublishedSalary(
        lower, upper, currency.strip().upper(), _PERIODS[_label(period)]
    )
