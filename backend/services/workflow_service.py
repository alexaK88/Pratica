from backend.core.agent_models import AgentPlan, TaskKey
from backend.core.knowledge import ProcedureKnowledge

from backend.core.models import (
    AdministrativeCase,
    AdministrativeTask,
    CaseStatus,
    OfficialSource,
    ProcedureType,
)


# ============================================================
# Task catalogue
# ============================================================

TASK_CATALOGUE = {

    # --------------------------------------------------------
    # Declaration of hospitality
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Residence permit renewal
    # --------------------------------------------------------

    TaskKey.VERIFY_PERMIT_TYPE: {
        "title": "Confirm your residence permit category",
        "description": (
            "Identify the category of your existing permit "
            "before selecting renewal requirements."
        ),
        "source_ids": [
            "permit-national-procedure",
        ],
    },

    TaskKey.VERIFY_RENEWAL_TIMING: {
        "title": "Verify renewal timing",
        "description": (
            "Review your permit expiry date and confirm "
            "the applicable renewal timing with current "
            "official guidance."
        ),
        "source_ids": [
            "permit-national-procedure",
        ],
    },

    TaskKey.VERIFY_RENEWAL_CHANNEL: {
        "title": "Identify the correct renewal channel",
        "description": (
            "Confirm whether your permit category requires "
            "a postal application or another procedure."
        ),
        "source_ids": [
            "permit-national-procedure",
        ],
    },

    TaskKey.REVIEW_RENEWAL_DOCUMENTS: {
        "title": "Review renewal documentation",
        "description": (
            "Consult the official requirements for your "
            "specific permit category before preparing "
            "the application documents."
        ),
        "source_ids": [
            "permit-national-procedure",
        ],
    },

    TaskKey.REVIEW_STUDENT_REQUIREMENTS: {
        "title": "Review study permit requirements",
        "description": (
            "If your permit is issued for study purposes, "
            "verify the applicable enrolment, academic "
            "progress and other renewal requirements."
        ),
        "source_ids": [
            "permit-student-requirements",
        ],
    },

    # --------------------------------------------------------
    # Change of residence
    # --------------------------------------------------------

    TaskKey.VERIFY_RESIDENCE_ELIGIBILITY: {
        "title": "Confirm residence registration eligibility",
        "description": (
            "Establish whether your situation concerns "
            "a change of existing registered residence "
            "or a different registration procedure."
        ),
        "source_ids": [
            "residence-national-anpr",
        ],
    },

    TaskKey.VERIFY_RESIDENCE_CHANNEL: {
        "title": "Verify the residence-change procedure",
        "description": (
            "Check eligibility for ANPR and consult "
            "current municipal instructions, including "
            "appointment requirements where applicable."
        ),
        "source_ids": [
            "residence-national-anpr",
            "residence-pavia-service",
            "residence-pavia-appointments",
        ],
    },

    TaskKey.REVIEW_RESIDENCE_DOCUMENTS: {
        "title": "Review residence registration documents",
        "description": (
            "Confirm the documents required for your "
            "housing and registration circumstances."
        ),
        "source_ids": [
            "residence-national-anpr",
            "residence-pavia-service",
        ],
    },
}


# ============================================================
# Mandatory hospitality tasks
# Retained for compatibility with existing tests
# ============================================================

REQUIRED_TASKS = [
    TaskKey.VERIFY_DEADLINE,
    TaskKey.CONFIRM_APPLICABILITY,
    TaskKey.VERIFY_LOCAL_PROCESS,
]


# ============================================================
# Allowed tasks for each administrative procedure
# ============================================================

PROCEDURE_TASKS = {

    ProcedureType.HOSPITALITY: [
        *REQUIRED_TASKS,
        TaskKey.COLLECT_INFORMATION,
        TaskKey.VERIFY_ATTACHMENTS,
    ],

    ProcedureType.RESIDENCE_PERMIT_RENEWAL: [
        TaskKey.VERIFY_PERMIT_TYPE,
        TaskKey.VERIFY_RENEWAL_TIMING,
        TaskKey.VERIFY_RENEWAL_CHANNEL,
        TaskKey.REVIEW_RENEWAL_DOCUMENTS,
        TaskKey.REVIEW_STUDENT_REQUIREMENTS,
    ],

    ProcedureType.RESIDENCE_CHANGE: [
        TaskKey.VERIFY_RESIDENCE_ELIGIBILITY,
        TaskKey.VERIFY_RESIDENCE_CHANNEL,
        TaskKey.REVIEW_RESIDENCE_DOCUMENTS,
    ],
}


# ============================================================
# Mandatory tasks for each administrative procedure
# ============================================================

REQUIRED_TASKS_BY_PROCEDURE = {

    ProcedureType.HOSPITALITY: REQUIRED_TASKS,

    ProcedureType.RESIDENCE_PERMIT_RENEWAL: [
        TaskKey.VERIFY_PERMIT_TYPE,
        TaskKey.VERIFY_RENEWAL_TIMING,
        TaskKey.VERIFY_RENEWAL_CHANNEL,
    ],

    ProcedureType.RESIDENCE_CHANGE: [
        TaskKey.VERIFY_RESIDENCE_ELIGIBILITY,
        TaskKey.VERIFY_RESIDENCE_CHANNEL,
    ],
}


# ============================================================
# Procedure support validation
# ============================================================

def supports_workflow(
    procedure: ProcedureType,
) -> bool:

    return procedure in PROCEDURE_TASKS


# ============================================================
# Administrative task construction
# ============================================================

def build_tasks(
    plan: AgentPlan,
    knowledge: ProcedureKnowledge,
) -> list[AdministrativeTask]:

    # Reject unsupported procedures.

    if (
        not knowledge.supported
        or not supports_workflow(knowledge.procedure)
    ):
        return []

    # Retrieve allowed and mandatory task identifiers.

    allowed_tasks = set(
        PROCEDURE_TASKS[knowledge.procedure]
    )

    required_tasks = REQUIRED_TASKS_BY_PROCEDURE[
        knowledge.procedure
    ]

    # Identify source references that are actually available
    # for the current procedure and municipality.

    available_sources = {
        source.id
        for source in knowledge.sources
    }

    # Combine mandatory tasks with AI-selected tasks.
    # Remove duplicates while preserving their order.

    ordered_keys = list(dict.fromkeys([
        *required_tasks,
        *plan.selected_tasks,
    ]))

    tasks: list[AdministrativeTask] = []

    for key in ordered_keys:

        # Prevent cross-procedure task generation.

        if key not in allowed_tasks:
            continue

        template = TASK_CATALOGUE[key]

        # Create a validated administrative task.

        task = AdministrativeTask(
            title=template["title"],
            description=template["description"],

            source_ids=[
                source_id
                for source_id in template["source_ids"]
                if source_id in available_sources
            ],

            requires_human_review=True,
        )

        tasks.append(task)

    return tasks


# ============================================================
# Apply initial agent analysis to an administrative case
# ============================================================

def apply_analysis(
    case: AdministrativeCase,
    knowledge: ProcedureKnowledge,
    plan: AgentPlan | None,
) -> AdministrativeCase:

    # Assign the identified administrative procedure.

    case.procedure = knowledge.procedure

    # Convert knowledge sources into persistent case sources.

    case.sources = [
        OfficialSource(
            id=source.id,
            title=source.title,
            authority=source.authority,
            url=source.url,

            jurisdiction=source.municipality or "Italy",

            checked_on=source.checked_on,

            evidence_status=source.evidence_status.value,

            limitations=list(source.limitations),
        )
        for source in knowledge.sources
    ]

    # Preserve unresolved administrative questions.

    case.analysis_notes = list(
        knowledge.unresolved_questions
    )

    # Initialize the roadmap and clarification questions.

    case.tasks = []
    case.clarification_questions = []

    # Construct the roadmap when a supported plan exists.

    if plan is not None:

        case.tasks = build_tasks(
            plan=plan,
            knowledge=knowledge,
        )

        case.clarification_questions = [
            question.strip()[:300]
            for question in plan.clarification_questions[:4]
            if question.strip()
        ]

    # Explicitly expose unverified local requirements.

    if not knowledge.local_guidance_verified:

        case.analysis_notes.append(
            "Current local administrative instructions "
            "have not been fully verified."
        )

    # AI-generated administrative workflows require review.

    case.status = CaseStatus.NEEDS_REVIEW

    return case