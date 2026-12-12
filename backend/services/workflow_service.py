from backend.core.agent_models import AgentPlan, TaskKey
from backend.core.knowledge import ProcedureKnowledge

from backend.core.models import (
    AdministrativeCase,
    AdministrativeTask,
    CaseStatus,
    OfficialSource,
    ProcedureType,
)


TASK_CATALOGUE = {
    TaskKey.VERIFY_DEADLINE: {
        "title": "Verify the reporting deadline",
        "description": (
            "Indexed official guidance refers to a general "
            "48-hour reporting deadline. Confirm whether "
            "this applies to your circumstances and verify "
            "the current requirements promptly."
        ),
        "source_ids": [
            "hospitality-national-police",
        ],
    },

    TaskKey.CONFIRM_APPLICABILITY: {
        "title": "Confirm whether the declaration is required",
        "description": (
            "Establish whether the hospitality declaration "
            "obligation applies to the host and guest "
            "under the current legislation."
        ),
        "source_ids": [
            "hospitality-national-police",
            "hospitality-national-legislation",
        ],
    },

    TaskKey.VERIFY_LOCAL_PROCESS: {
        "title": "Verify the local submission procedure",
        "description": (
            "Contact or consult the competent local public "
            "security authority to confirm the accepted "
            "form, submission channel and appointment rules."
        ),
        "source_ids": [
            "hospitality-national-police",
            "hospitality-pavia-authority",
        ],
    },

    TaskKey.COLLECT_INFORMATION: {
        "title": "Review host and guest information",
        "description": (
            "Historical parliamentary documentation identifies "
            "host and guest details, identification information "
            "and accommodation details as relevant. Confirm "
            "the currently required fields before completing "
            "the official form."
        ),
        "source_ids": [
            "hospitality-national-legislation",
        ],
    },

    TaskKey.VERIFY_ATTACHMENTS: {
        "title": "Verify supporting documents",
        "description": (
            "Check which supporting documents and copies "
            "are currently required by the competent "
            "authority. The available knowledge does not "
            "establish a complete attachment checklist."
        ),
        "source_ids": [
            "hospitality-pavia-authority",
        ],
    },
}


REQUIRED_TASKS = [
    TaskKey.VERIFY_DEADLINE,
    TaskKey.CONFIRM_APPLICABILITY,
    TaskKey.VERIFY_LOCAL_PROCESS,
]


def build_tasks(
    plan: AgentPlan,
    knowledge: ProcedureKnowledge,
) -> list[AdministrativeTask]:

    if (
        not knowledge.supported
        or knowledge.procedure != ProcedureType.HOSPITALITY
    ):
        return []

    available_sources = {
        source.id for source in knowledge.sources
    }

    ordered_keys = list(dict.fromkeys([
        *REQUIRED_TASKS,
        *plan.selected_tasks,
    ]))

    tasks: list[AdministrativeTask] = []

    for key in ordered_keys:

        template = TASK_CATALOGUE[key]

        tasks.append(
            AdministrativeTask(
                title=template["title"],
                description=template["description"],
                source_ids=[
                    source_id
                    for source_id in template["source_ids"]
                    if source_id in available_sources
                ],
                requires_human_review=True,
            )
        )

    return tasks


def apply_analysis(
    case: AdministrativeCase,
    knowledge: ProcedureKnowledge,
    plan: AgentPlan | None,
) -> AdministrativeCase:

    case.procedure = knowledge.procedure

    case.sources = [
        OfficialSource(
            id=source.id,
            title=source.title,
            authority=source.authority,
            url=source.url,
            jurisdiction=source.municipality or "Italy",
            checked_on=source.checked_on,
            evidence_status=source.evidence_status.value,
            limitations=source.limitations,
        )
        for source in knowledge.sources
    ]

    case.analysis_notes = list(
        knowledge.unresolved_questions
    )

    case.tasks = []
    case.clarification_questions = []

    if plan is not None:

        case.tasks = build_tasks(plan, knowledge)

        case.clarification_questions = [
            question.strip()[:300]
            for question in plan.clarification_questions[:4]
            if question.strip()
        ]

    if not knowledge.local_guidance_verified:
        case.analysis_notes.append(
            "Current local administrative instructions "
            "have not been fully verified."
        )

    case.status = CaseStatus.NEEDS_REVIEW

    return case