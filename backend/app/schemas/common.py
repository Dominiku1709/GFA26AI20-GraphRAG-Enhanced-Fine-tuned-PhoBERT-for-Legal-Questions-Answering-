"""Shared building blocks. Class names equal the schema names in `contract/openapi.yaml`."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, RootModel

UNIT_ID_PATTERN = r"^[A-Za-z0-9_]+(\.[A-Za-z0-9]+)*$"
CHUNK_ID_PATTERN = r"^F[0-9]+\.P[0-9]+\.C[0-9]+$"  # attachment chunk: F{file index}.P{page}.C{chunk} (v2.3.0)


def _iso_utc(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# ISO 8601 UTC with millisecond precision, e.g. `2026-10-01T09:01:10.823Z` (contract section 2).
UtcDateTime = Annotated[datetime, PlainSerializer(_iso_utc, return_type=str, when_used="json")]


class ApiModel(BaseModel):
    """Every contract object has `additionalProperties: false`; responses always carry every field."""

    model_config = ConfigDict(extra="forbid")


ChunkId = Annotated[str, Field(pattern=CHUNK_ID_PATTERN)]


class UnitIdString(RootModel[str]):
    root: Annotated[str, Field(pattern=UNIT_ID_PATTERN)]


class CheckIssueCode(StrEnum):
    E1 = "E1"
    E2 = "E2"
    E3 = "E3"
    E4 = "E4"
    E5 = "E5"
    E6 = "E6"
    E7 = "E7"
    E8 = "E8"
    W1 = "W1"
    W2 = "W2"
    W3 = "W3"
    W4 = "W4"
    KL1 = "KL1"  # v2.2.0, case analysis only


class InForceStatus(StrEnum):
    in_force = "in_force"
    expired = "expired"
