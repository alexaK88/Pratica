from backend.core.models import ProcedureType
from backend.core.knowledge import SourceScope

from backend.services.knowledge_service import (
    knowledge_service,
)


def test_hospitality_pavia():

    result = knowledge_service.get_knowledge(
        procedure=ProcedureType.HOSPITALITY,
        municipality="Pavia",
    )

    assert result.supported is True
    assert len(result.sources) == 3

    assert result.local_guidance_verified is False


def test_hospitality_torino():

    result = knowledge_service.get_knowledge(
        procedure=ProcedureType.HOSPITALITY,
        municipality="Torino",
    )

    assert result.supported is True
    assert len(result.sources) == 2

    assert all(
        source.scope == SourceScope.NATIONAL
        for source in result.sources
    )


def test_municipality_case_insensitive():

    result = knowledge_service.get_knowledge(
        procedure=ProcedureType.HOSPITALITY,
        municipality="  pAVIA  ",
    )

    assert len(result.sources) == 3


def test_unsupported_procedure():

    result = knowledge_service.get_knowledge(
        procedure=ProcedureType.RESIDENCE_CHANGE,
        municipality="Pavia",
    )

    assert result.supported is False
    assert result.sources == []
    assert result.unresolved_questions


def test_unverified_information_is_exposed():

    result = knowledge_service.get_knowledge(
        procedure=ProcedureType.HOSPITALITY,
        municipality="Pavia",
    )

    assert result.local_guidance_verified is False
    assert result.unresolved_questions

    assert all(
        source.limitations
        for source in result.sources
    )


def test_source_ids_are_unique():

    sources = knowledge_service.load_sources()

    ids = [source.id for source in sources]

    assert len(ids) == len(set(ids))