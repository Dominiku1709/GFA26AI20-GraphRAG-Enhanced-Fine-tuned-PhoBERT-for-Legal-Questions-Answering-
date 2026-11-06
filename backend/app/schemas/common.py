"""Shared building blocks. Class names equal the schema names in `contract/openapi.yaml`."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, RootModel

UNIT_ID_PATTERN = r"^[A-Za-z0-9_]+(\.[A-Za-z0-9]+)*$"


def _iso_utc(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# ISO 8601 UTC with millisecond precision, e.g. `2026-10-01T09:01:10.823Z` (contract section 2).
UtcDateTime = Annotated[datetime, PlainSerializer(_iso_utc, return_type=str, when_used="json")]


class ApiModel(BaseModel):
    """Every contract object has `additionalProperties: false`; responses always carry every field."""

    model_config = ConfigDict(extra="forbid")


class UnitIdString(RootModel[str]):
    root: Annotated[str, Field(pattern=UNIT_ID_PATTERN)]


class InForceStatus(StrEnum):
    in_force = "in_force"
    expired = "expired"
