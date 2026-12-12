from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class CorrespondenceObjective(StrEnum):

    REQUEST_INFORMATION = "request_information"
    REQUEST_DOCUMENTS = "request_documents"
    REQUEST_APPOINTMENT = "request_appointment"
    CLARIFY_PROCEDURE = "clarify_procedure"
    REQUEST_STATUS_UPDATE = "request_status_update"


class CorrespondenceRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    objective: CorrespondenceObjective

    additional_context: str = Field(
        default="",
        max_length=1000,
    )

    consent: bool


class CorrespondenceDraft(BaseModel):

    model_config = ConfigDict(extra="forbid")

    subject: str
    body: str
    explanation: str
    review_points: list[str]