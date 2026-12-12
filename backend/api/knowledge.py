from fastapi import APIRouter, Query

from backend.core.models import ProcedureType
from backend.core.knowledge import ProcedureKnowledge

from backend.services.knowledge_service import (
    knowledge_service,
)


router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge"],
)


@router.get(
    "/{procedure}",
    response_model=ProcedureKnowledge,
)
def get_procedure_knowledge(
    procedure: ProcedureType,
    municipality: str = Query(
        min_length=1,
        max_length=100,
    ),
):
    return knowledge_service.get_knowledge(
        procedure=procedure,
        municipality=municipality,
    )