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


class DocumentAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    instruction: str = Field(min_length=1, max_length=400)
    page: int = Field(ge=1)
    evidence: str = Field(min_length=1, max_length=300)
    date_as_written: str = Field(default="", max_length=100)


class EvidenceMatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    evidence_id: str = Field(min_length=1,max_length=80)
    page: int = Field(ge=1)
    reason: str = Field(min_length=1,max_length=300)
    # Set by the application after validation, not trusted from the model.
    requirement_fingerprint: str = Field(default='',max_length=64)


class DocumentAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: str
    title: str
    language: str
    summary: str

    fields: list[DocumentField]
    missing_information: list[str]
    warnings: list[str]
    requested_actions: list[DocumentAction] = Field(default_factory=list, max_length=8)
    evidence_matches: list[EvidenceMatch] = Field(default_factory=list,max_length=8)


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