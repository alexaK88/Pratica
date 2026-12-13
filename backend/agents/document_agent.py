import json
import logging

from google.genai import types
from backend.autopilot.gateway import session

from backend.core.config import settings

from backend.core.document_models import (
    DocumentAnalysis,
)

from backend.core.models import AdministrativeCase

from backend.agents.prompts import (
    DOCUMENT_ANALYSIS_PROMPT,
)


logger = logging.getLogger(__name__)


class DocumentAgent:

    def analyze(
        self,
        pdf_bytes: bytes,
        case: AdministrativeCase,
    ) -> DocumentAnalysis:

        if not settings.gemini_api_key:
            raise RuntimeError(
                "Gemini API key is not configured."
            )

        context = {
            "procedure": case.procedure.value,
            "municipality": case.municipality,
            "requested_language": case.language,
        }

        if case.navigator_profile:
            from backend.navigator.plans import build_plan
            profile=case.navigator_profile
            plan=build_plan(profile.goal,**profile.answers.model_dump())
            context['candidate_evidence']=[{'id':d['id'],'title':d['title'],'detail':d['detail']} for d in plan['documents']]

        with session("document_analysis") as client:

            response = client.models.generate_content(
                model=settings.gemini_model,

                contents=[
                    types.Part.from_bytes(
                        data=pdf_bytes,
                        mime_type="application/pdf",
                    ),

                    types.Part.from_text(
                        text=json.dumps(
                            context,
                            ensure_ascii=False,
                        )
                    ),
                ],

                config=types.GenerateContentConfig(
                    system_instruction=(
                        DOCUMENT_ANALYSIS_PROMPT
                    ),

                    response_mime_type="application/json",

                    response_json_schema=(
                        DocumentAnalysis.model_json_schema()
                    ),

                    max_output_tokens=8192,
                ),
            )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty document analysis."
            )

        analysis = DocumentAnalysis.model_validate_json(
            response.text
        )

        logger.info(
            "Document analyzed: fields=%d, warnings=%d",
            len(analysis.fields),
            len(analysis.warnings),
        )

        return analysis


document_agent = DocumentAgent()