"""Shared API contract pieces."""

from typing import Literal

from pydantic import BaseModel

Locale = Literal["en", "zh-TW"]


class SourceRef(BaseModel):
    org: str
    title: str
    url: str
    shown_date: str | None = None   # date printed on the source page
    retrieved: str                  # date this project read the page


class FieldError(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    stage: str
    request_id: str
    fields: list[FieldError] = []


class ErrorResponse(BaseModel):
    error: ErrorBody
