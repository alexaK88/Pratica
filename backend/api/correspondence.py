from fastapi import APIRouter, HTTPException

from google.genai.errors import APIError
from httpx import RequestError

from backend.core.config import settings

from backend.core.models import CaseStatus

from backend.core.correspondence_models import (
    CorrespondenceRequest,
    CorrespondenceDraft,
)

from backend.agents.correspondence_agent import (
    correspondence_agent,
)

from backend.services.case_service import case_service

from backend.services.workflow_service import (
    supports_workflow,
)


router = APIRouter(
    prefix="/cases",
    tags=["Correspondence"],
)


@router.post(
    "/{case_id}/correspondence",
    response_model=CorrespondenceDraft,
)
def generate_correspondence(
    case_id: str,
    request: CorrespondenceRequest,
):

    if not request.consent:
        raise HTTPException(
            status_code=400,
            detail="Processing consent is required.",
        )

    case = case_service.get_case(case_id)

    if case is None:
        raise HTTPException(
            status_code=404,
            detail="Case not found.",
        )

    if (
        case.status == CaseStatus.CREATED
        or not supports_workflow(case.procedure)
    ):
        raise HTTPException(
            status_code=409,
            detail="Analyze a supported administrative case first.",
        )

    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured.",
        )

    try:

        return correspondence_agent.generate(
            case=case,
            request=request,
        )

    except APIError as error:

        if error.code == 429:
            raise HTTPException(
                status_code=429,
                detail="AI usage limit reached.",
            ) from error

        raise HTTPException(
            status_code=502,
            detail="Unable to generate correspondence.",
        ) from error

    except (RequestError, TimeoutError) as error:

        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the AI provider.",
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=502,
            detail="The generated draft could not be validated.",
        ) from error