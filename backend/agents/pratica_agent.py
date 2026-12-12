import json
import logging

from google import genai
from google.genai import types

from backend.core.agent_models import AgentPlan
from backend.core.config import settings
from backend.core.knowledge import ProcedureKnowledge

from backend.core.models import (
    AdministrativeCase,
    ProcedureType,
)

from backend.agents.prompts import (
    CLASSIFICATION_PROMPT,
    PLANNING_PROMPT,
)

from backend.agents.tools import (
    GET_KNOWLEDGE_TOOL,
    execute_knowledge_tool,
)

from backend.services.workflow_service import (
    TASK_CATALOGUE,
    PROCEDURE_TASKS,
    supports_workflow
)

from backend.agents.prompts import REFINEMENT_PROMPT

from backend.services.knowledge_service import (
    knowledge_service,
)


logger = logging.getLogger(__name__)


class PraticaAgent:

    def analyze(
        self,
        case: AdministrativeCase,
    ) -> tuple[ProcedureKnowledge, AgentPlan | None]:

        if not settings.gemini_api_key:
            raise RuntimeError(
                "Gemini API key is not configured."
            )

        with genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(
                timeout=60_000,
            ),
        ) as client:

            user_context = {
                "situation": case.situation,
                "municipality": case.municipality,
                "language": case.language,
            }

            knowledge = self._retrieve_knowledge(
                client=client,
                user_context=user_context,
                municipality=case.municipality,
            )

            if (
                not knowledge.supported
                or not supports_workflow(knowledge.procedure)
            ):
                return knowledge, None

            plan = self._generate_plan(
                client=client,
                user_context=user_context,
                knowledge=knowledge,
            )

            return knowledge, plan

    def _retrieve_knowledge(
        self,
        client: genai.Client,
        user_context: dict,
        municipality: str,
    ) -> ProcedureKnowledge:

        response = client.models.generate_content(
            model=settings.gemini_model,

            contents=json.dumps(
                user_context,
                ensure_ascii=False,
            ),

            config=types.GenerateContentConfig(
                system_instruction=CLASSIFICATION_PROMPT,

                tools=[GET_KNOWLEDGE_TOOL],

                automatic_function_calling=(
                    types.AutomaticFunctionCallingConfig(
                        disable=True,
                    )
                ),

                tool_config=types.ToolConfig(
                    function_calling_config=(
                        types.FunctionCallingConfig(
                            mode="ANY",
                            allowed_function_names=[
                                "get_procedure_knowledge"
                            ],
                        )
                    ),
                ),

                max_output_tokens=4096,
            ),
        )

        calls = response.function_calls or []

        if len(calls) != 1:
            raise ValueError(
                "Expected exactly one knowledge tool call."
            )

        call = calls[0]

        if call.name != "get_procedure_knowledge":
            raise ValueError(
                "Unexpected agent tool call."
            )

        knowledge = execute_knowledge_tool(
            arguments=dict(call.args or {}),
            municipality=municipality,
        )

        logger.info(
            "Knowledge retrieved: procedure=%s, sources=%d",
            knowledge.procedure.value,
            len(knowledge.sources),
        )

        return knowledge

    def _generate_plan(
        self,
        client: genai.Client,
        user_context: dict,
        knowledge: ProcedureKnowledge,
        system_instruction: str = PLANNING_PROMPT
    ) -> AgentPlan:

        planning_context = {
            "user_context": user_context,

            "knowledge": knowledge.model_dump(
                mode="json"
            ),

            "available_tasks": {
                key.value: TASK_CATALOGUE[key]
                for key in PROCEDURE_TASKS[knowledge.procedure]
            },
        }

        response = client.models.generate_content(
            model=settings.gemini_model,

            contents=json.dumps(
                planning_context,
                ensure_ascii=False,
            ),

            config=types.GenerateContentConfig(
                system_instruction=system_instruction,

                response_mime_type="application/json",

                response_json_schema=(
                    AgentPlan.model_json_schema()
                ),

                max_output_tokens=4096,
            ),
        )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty workflow."
            )

        plan = AgentPlan.model_validate_json(
            response.text
        )

        logger.info(
            "Workflow generated: tasks=%d, questions=%d",
            len(plan.selected_tasks),
            len(plan.clarification_questions),
        )

        return plan

    def refine(
        self,
        case: AdministrativeCase,
    ) -> tuple[ProcedureKnowledge, AgentPlan]:

        if not settings.gemini_api_key:
            raise RuntimeError(
                "Gemini API key is not configured."
            )

        knowledge = knowledge_service.get_knowledge(
            procedure=case.procedure,
            municipality=case.municipality,
        )

        if (
            not knowledge.supported
            or not supports_workflow(knowledge.procedure)
        ):
            raise ValueError(
                "This procedure cannot currently be refined."
            )

        user_context = {
            "situation": case.situation,
            "municipality": case.municipality,
            "language": case.language,
            "procedure": case.procedure.value,

            "clarification_history": [
                item.model_dump(mode="json")
                for item in case.clarification_history
            ],

            "outstanding_questions": (
                case.clarification_questions
            ),

            "existing_tasks": [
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

            plan = self._generate_plan(
                client=client,
                user_context=user_context,
                knowledge=knowledge,
                system_instruction=REFINEMENT_PROMPT,
            )

        return knowledge, plan


pratica_agent = PraticaAgent()