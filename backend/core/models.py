from datetime import date, datetime, timezone
from enum import StrEnum
from uuid import uuid4

from backend.core.document_models import DocumentReport
from backend.core.navigator_models import NavigatorProfile

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProcedureType(StrEnum):
    UNKNOWN = "unknown"
    HOSPITALITY = "hospitality"
    RESIDENCE_PERMIT_RENEWAL = "residence_permit_renewal"
    RESIDENCE_CHANGE = "residence_change"


class CaseStatus(StrEnum):
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    NEEDS_REVIEW = "needs_review"
    READY_FOR_SUBMISSION = "ready_for_submission"
    COMPLETED = "completed"


class TaskStatus(StrEnum):
    PENDING = "pending"
    BLOCKED = "blocked"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class OfficialSource(BaseModel):
    id: str
    title: str
    authority: str
    url: HttpUrl
    jurisdiction: str

    retrieved_at: datetime | None = None
    checked_on: date | None = None

    evidence_status: str = "unverified"

    limitations: list[str] = Field(default_factory=list)

class AdministrativeTask(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str

    status: TaskStatus = TaskStatus.PENDING

    dependencies: list[str] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list)

    deadline: datetime | None = None
    requires_human_review: bool = True


class CaseCreate(BaseModel):
    situation: str = Field(min_length=10, max_length=5000)
    municipality: str = Field(min_length=1, max_length=100)
    language: str = "en"

class ClarificationAnswer(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    question: str = Field(
        min_length=1,
        max_length=300,
    )

    answer: str = Field(
        min_length=1,
        max_length=1000,
    )


class CaseRefine(BaseModel):
    answers: list[ClarificationAnswer] = Field(
        min_length=1,
        max_length=4,
    )

    expected_updated_at: datetime

class AdministrativeCase(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))

    situation: str
    municipality: str
    language: str = "en"

    procedure: ProcedureType = ProcedureType.UNKNOWN
    status: CaseStatus = CaseStatus.CREATED

    tasks: list[AdministrativeTask] = Field(default_factory=list)
    sources: list[OfficialSource] = Field(default_factory=list)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    clarification_questions: list[str] = Field(
        default_factory=list
    )

    analysis_notes: list[str] = Field(
        default_factory=list
    )

    clarification_history: list[ClarificationAnswer] = Field(
        default_factory=list
    )

    documents: list[DocumentReport] = Field(
        default_factory=list
    )

    navigator_profile: NavigatorProfile | None = None

class TaskUpdate(BaseModel):
    status: TaskStatus