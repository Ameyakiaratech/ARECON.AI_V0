"""Request models for the Bid Query feature (contractor pre-bid queries).

Every text field is trimmed and length-limited. Control characters are rejected, so the values can be
written to a workbook safely.
"""

import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

MAX_QUERIES = 100
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Medium = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def _reject_control_characters(value: str) -> str:
    if _CONTROL_CHARS.search(value):
        raise ValueError("contains characters that cannot be used in a query")
    return value


class ContractorQueryItem(BaseModel):
    """One pre-bid query. Topic and query are required; the others may be left blank."""

    model_config = ConfigDict(extra="forbid")

    description: Medium = ""
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    reference: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    tender_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    query: Long

    @field_validator("description", "topic", "reference", "tender_text", "query")
    @classmethod
    def _no_control_characters(cls, value: str) -> str:
        return _reject_control_characters(value)


class ContractorQueryRequest(BaseModel):
    """The whole contractor query form. Produces one workbook per submission."""

    model_config = ConfigDict(extra="forbid")

    project_name: Short
    client_name: Short
    work_name: Short
    vendor_name: Short
    queries: list[ContractorQueryItem] = Field(min_length=1, max_length=MAX_QUERIES)

    @field_validator("project_name", "client_name", "work_name", "vendor_name")
    @classmethod
    def _no_control_characters(cls, value: str) -> str:
        return _reject_control_characters(value)
