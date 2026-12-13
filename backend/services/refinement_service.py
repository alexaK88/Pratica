from backend.core.agent_models import AgentPlan
from backend.core.knowledge import ProcedureKnowledge

from backend.core.models import (
    AdministrativeCase,
    CaseRefine,
    CaseStatus,
)

from backend.services.workflow_service import (
    apply_analysis,
)


class RefinementConflictError(Exception):
    pass


def prepare_refinement(
    case: AdministrativeCase,
    request: CaseRefine,
) -> AdministrativeCase:

    if case.status not in {
        CaseStatus.NEEDS_REVIEW,
        CaseStatus.IN_PROGRESS,
    }:
        raise RefinementConflictError(
            "This case cannot currently be refined."
        )

    if case.updated_at != request.expected_updated_at:
        raise RefinementConflictError(
            "The case has changed. Refresh and try again."
        )

    pending_questions = set(
        case.clarification_questions
    )

    submitted_questions = [
        item.question for item in request.answers
    ]

    if len(submitted_questions) != len(
        set(submitted_questions)
    ):
        raise RefinementConflictError(
            "Duplicate clarification answers."
        )

    if not set(submitted_questions).issubset(
        pending_questions
    ):
        raise RefinementConflictError(
            "One or more questions are no longer outstanding."
        )

    working_case = case.model_copy(deep=True)

    working_case.clarification_history.extend(
        request.answers
    )

    working_case.clarification_questions = [
        question
        for question in working_case.clarification_questions
        if question not in submitted_questions
    ]

    return working_case


def normalize_question(question: str) -> str:
    return " ".join(
        question.casefold().split()
    ).rstrip("?.!")


def apply_refinement(
    case: AdministrativeCase,
    knowledge: ProcedureKnowledge,
    plan: AgentPlan,
) -> AdministrativeCase:

    if (
        knowledge.procedure != case.procedure
        or knowledge.municipality.strip().casefold()
        != case.municipality.strip().casefold()
    ):
        raise ValueError(
            "Refinement evidence does not match the case."
        )

    generated_case = apply_analysis(
        case=case.model_copy(deep=True),
        knowledge=knowledge,
        plan=plan,
    )

    # Preserve the existing tasks, including their IDs,
    # completion status, deadlines and dependencies.

    existing_titles = {
        task.title for task in case.tasks
    }

    for task in generated_case.tasks:
        if task.title not in existing_titles:
            case.tasks.append(task)
            existing_titles.add(task.title)

    # Preserve previous source references.

    sources_by_id = {
        source.id: source for source in case.sources
    }

    for source in generated_case.sources:
        sources_by_id[source.id] = source

    case.sources = list(sources_by_id.values())

    # Avoid repeating answered or outstanding questions.

    seen_questions = {
        normalize_question(item.question)
        for item in case.clarification_history
    }

    new_questions = []

    for question in [
        *case.clarification_questions,
        *generated_case.clarification_questions,
    ]:

        normalized = normalize_question(question)

        if not normalized or normalized in seen_questions:
            continue

        new_questions.append(question)
        seen_questions.add(normalized)

    case.clarification_questions = new_questions[:4]

    # Never silently remove unresolved requirements.

    case.analysis_notes = list(dict.fromkeys([
        *case.analysis_notes,
        *generated_case.analysis_notes,
    ]))

    case.status = CaseStatus.NEEDS_REVIEW

    return case