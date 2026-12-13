import pymupdf

from backend.agents.document_agent import document_agent

from backend.core.config import settings

from backend.core.document_models import (
    DocumentAnalysis,
    DocumentReport,
)

from backend.core.models import (
    AdministrativeCase,
    CaseStatus,
)

from backend.storage import database


MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_PAGES = 10
MAX_FIELDS = 80
MAX_REPORTS = 10


class DocumentValidationError(Exception):
    pass


class DocumentConflictError(Exception):
    pass


def validate_pdf(pdf_bytes: bytes) -> int:

    if not pdf_bytes:
        raise DocumentValidationError(
            "The uploaded file is empty."
        )

    if len(pdf_bytes) > MAX_FILE_SIZE:
        raise DocumentValidationError(
            "The PDF exceeds the 5 MiB upload limit."
        )

    if not pdf_bytes.startswith(b"%PDF-"):
        raise DocumentValidationError(
            "The uploaded file is not a valid PDF."
        )

    try:
        with pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf",
        ) as document:

            if document.needs_pass:
                raise DocumentValidationError(
                    "Password-protected PDFs are not supported."
                )

            page_count = document.page_count

            if not 1 <= page_count <= MAX_PAGES:
                raise DocumentValidationError(
                    f"PDFs must contain 1 to {MAX_PAGES} pages."
                )

            return page_count

    except (RuntimeError, ValueError) as error:

        raise DocumentValidationError(
            "The PDF could not be opened."
        ) from error


def validate_analysis(
    analysis: DocumentAnalysis,
    page_count: int,
) -> None:

    if len(analysis.fields) > MAX_FIELDS:
        raise ValueError(
            "Too many extracted document fields."
        )

    for action in analysis.requested_actions:
        if not 1 <= action.page <= page_count:
            raise ValueError("Invalid requested action page reference.")

    for match in analysis.evidence_matches:
        if not 1 <= match.page <= page_count:
            raise ValueError('Invalid evidence match page reference.')

    for field in analysis.fields:

        if not 1 <= field.page <= page_count:
            raise ValueError(
                "Invalid document page reference."
            )


class DocumentService:

    def analyze_document(
        self,
        case_id: str,
        pdf_bytes: bytes,
    ) -> AdministrativeCase | None:

        case = database.get_case(case_id)

        if case is None:
            return None

        if case.status not in {
            CaseStatus.NEEDS_REVIEW,
            CaseStatus.IN_PROGRESS,
        }:
            raise DocumentConflictError(
                "Analyze your administrative case first."
            )

        if len(case.documents) >= MAX_REPORTS:
            raise DocumentConflictError(
                "The document report limit has been reached."
            )

        page_count = validate_pdf(pdf_bytes)

        analysis = document_agent.analyze(
            pdf_bytes=pdf_bytes,
            case=case,
        )

        validate_analysis(
            analysis=analysis,
            page_count=page_count,
        )

        if case.navigator_profile:
            from backend.navigator.plans import build_plan
            from backend.navigator.compiler import evidence_fingerprint
            profile=case.navigator_profile
            plan=build_plan(profile.goal,**profile.answers.model_dump())
            targets={d['id']:d for d in plan['documents']}
            valid=[]; seen=set()
            for match in analysis.evidence_matches:
                if match.evidence_id in targets and match.evidence_id not in seen:
                    match.requirement_fingerprint=evidence_fingerprint(plan,targets[match.evidence_id])
                    valid.append(match);seen.add(match.evidence_id)
            analysis.evidence_matches=valid
        else:
            analysis.evidence_matches=[]

        report = DocumentReport(
            page_count=page_count,
            analysis=analysis,
            model=settings.gemini_model,
        )

        def attach_report(
            current: AdministrativeCase,
        ) -> AdministrativeCase:

            if current.updated_at != case.updated_at:
                raise DocumentConflictError(
                    "The case changed during document analysis. "
                    "Refresh and try again."
                )

            current.documents.append(report)

            return current

        return database.update_case(
            case_id=case_id,
            updater=attach_report,
        )


document_service = DocumentService()