from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from google.genai.errors import APIError
from httpx import RequestError

from backend.core.config import settings
from backend.core.models import AdministrativeCase

from backend.services.document_service import (
    document_service,
    DocumentValidationError,
    DocumentConflictError,
    MAX_FILE_SIZE,
)


router = APIRouter(
    prefix="/cases",
    tags=["Documents"],
)


@router.post(
    "/{case_id}/documents",
    response_model=AdministrativeCase,
)
def analyze_document(
    case_id: str,
    file: UploadFile = File(...),
    consent: bool = Form(...),
):

    if not consent:
        raise HTTPException(
            status_code=400,
            detail="Document processing consent is required.",
        )

    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured.",
        )

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=415,
            detail="Only PDF documents are supported.",
        )

    try:
        pdf_bytes = file.file.read(MAX_FILE_SIZE + 1)

        if len(pdf_bytes) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="The PDF exceeds the upload limit.",
            )

        case = document_service.analyze_document(
            case_id=case_id,
            pdf_bytes=pdf_bytes,
        )

    except DocumentValidationError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except DocumentConflictError as error:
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
            detail="The AI provider could not analyze the document.",
        ) from error

    except (RequestError, TimeoutError) as error:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the AI provider.",
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=502,
            detail="The document analysis could not be validated.",
        ) from error

    finally:
        file.file.close()

    if case is None:
        raise HTTPException(
            status_code=404,
            detail="Case not found.",
        )

    return case