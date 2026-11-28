"""Authenticated registry candidate response models."""

from datetime import date
from typing import Literal

from pydantic import Field

from app.schemas.persistence import StrictModel


class RegistryCandidate(StrictModel):
    official_name: str = Field(min_length=1, max_length=300)
    registration_number: str = Field(min_length=1, max_length=16)
    jurisdiction: Literal["GB"] = "GB"
    registered_address: str | None = Field(default=None, max_length=600)
    company_status: str | None = Field(default=None, max_length=80)
    incorporation_date: date | None = None


class RegistrySearchResponse(StrictModel):
    query: str
    candidates: list[RegistryCandidate]
    source: Literal["Companies House"] = "Companies House"
