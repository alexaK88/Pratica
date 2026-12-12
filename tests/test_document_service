import pymupdf
import pytest

from backend.core.document_models import (
    DocumentAnalysis,
    DocumentField,
    FieldStatus,
)

from backend.services.document_service import (
    DocumentValidationError,
    validate_pdf,
    validate_analysis,
    MAX_FILE_SIZE,
)


def make_pdf(pages: int = 1) -> bytes:

    with pymupdf.open() as document:

        for _ in range(pages):

            page = document.new_page()

            page.insert_text(
                (50, 50),
                "Synthetic administrative test form",
            )

        return document.tobytes()


def test_valid_pdf():

    assert validate_pdf(make_pdf()) == 1


def test_empty_pdf_rejected():

    with pytest.raises(DocumentValidationError):
        validate_pdf(b"")


def test_invalid_pdf_rejected():

    with pytest.raises(DocumentValidationError):
        validate_pdf(b"This is not a PDF.")


def test_oversized_pdf_rejected():

    content = b"%PDF-" + b"0" * MAX_FILE_SIZE

    with pytest.raises(DocumentValidationError):
        validate_pdf(content)


def test_too_many_pages_rejected():

    with pytest.raises(DocumentValidationError):
        validate_pdf(make_pdf(pages=11))


def test_invalid_page_reference_rejected():

    analysis = DocumentAnalysis(
        document_type="test_form",
        title="Synthetic form",
        language="en",
        summary="Test document.",
        fields=[
            DocumentField(
                label="Signature",
                explanation="Signature area.",
                responsible_person="Applicant",
                status=FieldStatus.EMPTY,
                page=5,
            )
        ],
        missing_information=[],
        warnings=[],
    )

    with pytest.raises(ValueError):
        validate_analysis(
            analysis=analysis,
            page_count=1,
        )
