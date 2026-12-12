from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class FieldStatus(StrEnum):
    EMPTY = "empty"
    FILLED = "filled"
    UNCLEAR = "unclear"


class DocumentField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    explanation: str
    responsible_person: str
    status: FieldStatus
    page: int


class DocumentAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: str
    title: str
    language: str
    summary: str

    fields: list[DocumentField]
    missing_information: list[str]
    warnings: list[str]


class DocumentReport(BaseModel):
    id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    page_count: int
    analysis: DocumentAnalysis
    model: str

    analyzed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )