from google.genai import types

from backend.core.agent_models import KnowledgeRequest
from backend.core.models import ProcedureType
from backend.core.knowledge import ProcedureKnowledge

from backend.services.knowledge_service import (
    knowledge_service,
)


GET_KNOWLEDGE_TOOL = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_procedure_knowledge",
            description=(
                "Retrieve official administrative evidence "
                "for the procedure that best matches "
                "the user's situation."
            ),
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "procedure": types.Schema(
                        type=types.Type.STRING,
                        enum=[
                            procedure.value
                            for procedure in ProcedureType
                        ],
                    ),
                },
                required=["procedure"],
            ),
        ),
    ],
)


def execute_knowledge_tool(
    arguments: dict,
    municipality: str,
) -> ProcedureKnowledge:

    request = KnowledgeRequest.model_validate(
        arguments
    )

    return knowledge_service.get_knowledge(
        procedure=request.procedure,
        municipality=municipality,
    )