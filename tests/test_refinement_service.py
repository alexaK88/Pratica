import pytest

from backend.core.agent_models import (
    AgentPlan,
    TaskKey,
)

from backend.core.models import (
    AdministrativeCase,
    CaseRefine,
    CaseStatus,
    ClarificationAnswer,
    ProcedureType,
    TaskStatus,
)

from backend.services.knowledge_service import (
    knowledge_service,
)

from backend.services.workflow_service import (
    apply_analysis,
)

from backend.services.refinement_service import (
    RefinementConflictError,
    prepare_refinement,
    apply_refinement,
)


QUESTION = "When did your accommodation begin?"


@pytest.fixture
def knowledge():

    return knowledge_service.get_knowledge(
        ProcedureType.HOSPITALITY,
        "Pavia",
    )


@pytest.fixture
def case(knowledge):

    item = AdministrativeCase(
        situation="I need a hospitality declaration.",
        municipality="Pavia",
    )

    plan = AgentPlan(
        selected_tasks=[],
        clarification_questions=[QUESTION],
    )

    return apply_analysis(
        item,
        knowledge,
        plan,
    )


def make_request(case):

    return CaseRefine(
        answers=[
            ClarificationAnswer(
                question=QUESTION,
                answer="Yesterday.",
            )
        ],
        expected_updated_at=case.updated_at,
    )


def test_answer_is_preserved(case):

    result = prepare_refinement(
        case,
        make_request(case),
    )

    assert result.clarification_history[0].answer == (
        "Yesterday."
    )

    assert QUESTION not in result.clarification_questions

    # Original case remains unchanged.

    assert case.clarification_history == []


def test_completed_tasks_are_preserved(case, knowledge):

    case.tasks[0].status = TaskStatus.COMPLETED
    original_id = case.tasks[0].id

    plan = AgentPlan(
        selected_tasks=[TaskKey.COLLECT_INFORMATION],
        clarification_questions=[],
    )

    result = apply_refinement(
        case,
        knowledge,
        plan,
    )

    assert result.tasks[0].id == original_id
    assert result.tasks[0].status == TaskStatus.COMPLETED
    assert len(result.tasks) == 4


def test_answered_questions_not_repeated(case, knowledge):

    working_case = prepare_refinement(
        case,
        make_request(case),
    )

    plan = AgentPlan(
        selected_tasks=[],
        clarification_questions=[QUESTION],
    )

    result = apply_refinement(
        working_case,
        knowledge,
        plan,
    )

    assert QUESTION not in result.clarification_questions


def test_unknown_question_rejected(case):

    request = CaseRefine(
        answers=[
            ClarificationAnswer(
                question="Unrelated question",
                answer="Test answer",
            )
        ],
        expected_updated_at=case.updated_at,
    )

    with pytest.raises(RefinementConflictError):

        prepare_refinement(case, request)


def test_refinement_preserves_uncertainty(case, knowledge):

    original_notes = set(case.analysis_notes)

    plan = AgentPlan(
        selected_tasks=[],
        clarification_questions=[],
    )

    result = apply_refinement(
        case,
        knowledge,
        plan,
    )

    assert original_notes.issubset(
        set(result.analysis_notes)
    )

    assert result.status == CaseStatus.NEEDS_REVIEW


def test_stale_case_update_rejected(case):

    from datetime import timedelta

    request = make_request(case)

    case.updated_at += timedelta(seconds=1)

    with pytest.raises(RefinementConflictError):

        prepare_refinement(case, request)