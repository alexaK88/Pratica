import logging
from fastapi import APIRouter, HTTPException

from backend.core.models import (
    AdministrativeCase,
    CaseCreate,
    TaskUpdate
)

from backend.core.models import CaseRefine

from backend.services.refinement_service import (
    RefinementConflictError,
)

from backend.services.case_service import case_service
from backend.services.task_service import (
    TaskNotFoundError,
    TaskConflictError
)
from google.genai.errors import APIError
from httpx import RequestError

from backend.core.config import settings


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/cases",
    tags=["Cases"],
)

@router.post(
    "/{case_id}/analyze",
    response_model=AdministrativeCase,
)
def analyze_case(case_id: str):

    case = case_service.get_case(case_id)

    if case is None:
        raise HTTPException(
            status_code=404,
            detail="Case not found.",
        )

    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured.",
        )

    try:
        return case_service.analyze_case(case)

    except APIError as error:

        logger.warning(
            "Gemini API request failed: status=%s",
            error.code,
        )

        if error.code == 429:
            raise HTTPException(
                status_code=429,
                detail=(
                    "The AI usage limit has been reached. "
                    "Please try again later."
                ),
            ) from error

        raise HTTPException(
            status_code=502,
            detail="The AI provider could not process the request.",
        ) from error

    except (RequestError, TimeoutError) as error:

        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the AI provider.",
        ) from error

    except ValueError as error:

        logger.warning(
            "Agent workflow validation failed."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "The agent could not produce "
                "a valid administrative workflow."
            ),
        ) from error

@router.post(
    "",
    response_model=AdministrativeCase,
    status_code=201,
)
def create_case(request: CaseCreate):

    return case_service.create_case(request)


@router.get(
    "",
    response_model=list[AdministrativeCase],
)
def list_cases():

    return case_service.list_cases()


@router.get(
    "/{case_id}",
    response_model=AdministrativeCase,
)
def get_case(case_id: str):

    case = case_service.get_case(case_id)

    if case is None:
        raise HTTPException(
            status_code=404,
            detail="Case not found",
        )

    return case

@router.patch(
    "/{case_id}/tasks/{task_id}",
    response_model=AdministrativeCase,
)
def update_task(
    case_id: str,
    task_id: str,
    request: TaskUpdate,
):

    try:

        case = case_service.update_task(
            case_id=case_id,
            task_id=task_id,
            status=request.status,
        )

    except TaskNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error

    except TaskConflictError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    if case is None:

        raise HTTPException(
            status_code=404,
            detail="Case not found.",
        )

    return case

@router.post(
    "/{case_id}/refine",
    response_model=AdministrativeCase,
)
def refine_case(
    case_id: str,
    request: CaseRefine,
):

    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured.",
        )

    try:
        case = case_service.refine_case(
            case_id=case_id,
            request=request,
        )

    except RefinementConflictError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    except APIError as error:
        if error.code == 429:
            raise HTTPException(
                status_code=429,
                detail="AI usage limit reached.",
            ) from error

        raise HTTPException(
            status_code=502,
            detail="The AI provider could not refine the case.",
        ) from error

    except (RequestError, TimeoutError) as error:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the AI provider.",
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=502,
            detail="Unable to generate a valid refinement.",
        ) from error

    if case is None:
        raise HTTPException(
            status_code=404,
            detail="Case not found.",
        )

    return case