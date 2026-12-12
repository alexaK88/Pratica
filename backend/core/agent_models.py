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


class AgentPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_tasks: list[TaskKey]
    clarification_questions: list[str]