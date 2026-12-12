from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl

from backend.core.models import ProcedureType


class SourceScope(StrEnum):
    NATIONAL = "national"
    LOCAL = "local"


class EvidenceStatus(StrEnum):
    INDEXED = "indexed"
    HISTORICAL = "historical"
    UNVERIFIED = "unverified"


class KnowledgeSource(BaseModel):
    id: str
    title: str
    authority: str
    url: HttpUrl

    scope: SourceScope
    municipality: str | None = None

    procedure: ProcedureType

    checked_on: date
    evidence_status: EvidenceStatus

    facts: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ProcedureKnowledge(BaseModel):
    procedure: ProcedureType
    municipality: str

    supported: bool = False
    local_guidance_verified: bool = False

    sources: list[KnowledgeSource] = Field(
        default_factory=list
    )

    unresolved_questions: list[str] = Field(
        default_factory=list
    )