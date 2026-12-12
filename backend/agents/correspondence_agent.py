import json

from google import genai
from google.genai import types

from backend.core.config import settings

from backend.core.models import AdministrativeCase

from backend.core.correspondence_models import (
    CorrespondenceRequest,
    CorrespondenceDraft,
)

from backend.agents.prompts import (
    CORRESPONDENCE_PROMPT,
)


class CorrespondenceAgent:

    def generate(
        self,
        case: AdministrativeCase,
        request: CorrespondenceRequest,
    ) -> CorrespondenceDraft:

        if not settings.gemini_api_key:
            raise RuntimeError(
                "Gemini API key is not configured."
            )

        if not request.consent:
            raise ValueError(
                "Processing consent is required."
            )

        context = {
            "procedure": case.procedure.value,
            "municipality": case.municipality,
            "requested_language": case.language,
            "situation": case.situation,

            "objective": request.objective.value,
            "additional_context": request.additional_context,

            "unresolved_requirements": case.analysis_notes,

            "clarification_history": [
                item.model_dump(mode="json")
                for item in case.clarification_history
            ],

            "tasks": [
                {
                    "title": task.title,
                    "status": task.status.value,
                }
                for task in case.tasks
            ],
        }

        with genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(
                timeout=60_000,
            ),
        ) as client:

            response = client.models.generate_content(
                model=settings.gemini_model,

                contents=json.dumps(
                    context,
                    ensure_ascii=False,
                ),

                config=types.GenerateContentConfig(
                    system_instruction=(
                        CORRESPONDENCE_PROMPT
                    ),

                    response_mime_type="application/json",

                    response_json_schema=(
                        CorrespondenceDraft.model_json_schema()
                    ),

                    max_output_tokens=4096,
                ),
            )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty correspondence draft."
            )

        draft = CorrespondenceDraft.model_validate_json(
            response.text
        )

        if (
            not draft.subject.strip()
            or not draft.body.strip()
            or not draft.explanation.strip()
        ):
            raise ValueError(
                "The correspondence draft is incomplete."
            )

        return draft


correspondence_agent = CorrespondenceAgent()