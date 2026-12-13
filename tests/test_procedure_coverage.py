import pytest

from backend.core.agent_models import AgentPlan, TaskKey
from backend.core.models import ProcedureType

from backend.services.knowledge_service import knowledge_service

from backend.services.workflow_service import (
    build_tasks,
    TASK_CATALOGUE,
    REQUIRED_TASKS_BY_PROCEDURE,
)


@pytest.mark.parametrize(
    "procedure",
    [
        ProcedureType.HOSPITALITY,
        ProcedureType.RESIDENCE_PERMIT_RENEWAL,
        ProcedureType.RESIDENCE_CHANGE,
    ],
)
def test_supported_workflow(procedure):

    knowledge = knowledge_service.get_knowledge(
        procedure,
        "Pavia",
    )

    plan = AgentPlan(
        selected_tasks=[],
        clarification_questions=[],
    )

    tasks = build_tasks(plan, knowledge)

    assert knowledge.supported
    assert tasks

    expected_titles = {
        TASK_CATALOGUE[key]["title"]
        for key in REQUIRED_TASKS_BY_PROCEDURE[procedure]
    }

    assert expected_titles.issubset(
        {task.title for task in tasks}
    )


def test_cross_procedure_tasks_are_rejected():

    knowledge = knowledge_service.get_knowledge(
        ProcedureType.RESIDENCE_CHANGE,
        "Pavia",
    )

    plan = AgentPlan(
        selected_tasks=[TaskKey.COLLECT_INFORMATION],
        clarification_questions=[],
    )

    tasks = build_tasks(plan, knowledge)

    assert TASK_CATALOGUE[
        TaskKey.COLLECT_INFORMATION
    ]["title"] not in {
        task.title for task in tasks
    }


def test_pavia_sources_do_not_leak_into_torino():

    knowledge = knowledge_service.get_knowledge(
        ProcedureType.RESIDENCE_CHANGE,
        "Torino",
    )

    assert all(
        source.municipality is None
        for source in knowledge.sources
    )