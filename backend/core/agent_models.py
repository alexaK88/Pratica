from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from backend.core.models import ProcedureType


class KnowledgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    procedure: ProcedureType


class TaskKey(StrEnum):
    VERIFY_DEADLINE = "verify_deadline"
    CONFIRM_APPLICABILITY = "confirm_applicability"
    VERIFY_LOCAL_PROCESS = "verify_local_process"
    COLLECT_INFORMATION = "collect_information"
    VERIFY_ATTACHMENTS = "verify_attachments"
    VERIFY_PERMIT_TYPE = "verify_permit_type"
    VERIFY_RENEWAL_TIMING = "verify_renewal_timing"
    VERIFY_RENEWAL_CHANNEL = "verify_renewal_channel"
    REVIEW_RENEWAL_DOCUMENTS = "review_renewal_documents"
    REVIEW_STUDENT_REQUIREMENTS = "review_student_requirements"

    VERIFY_RESIDENCE_ELIGIBILITY = "verify_residence_eligibility"
    VERIFY_RESIDENCE_CHANNEL = "verify_residence_channel"
    REVIEW_RESIDENCE_DOCUMENTS = "review_residence_documents"


class AgentPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_tasks: list[TaskKey]
    clarification_questions: list[str]