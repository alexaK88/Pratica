import pytest

from backend.core.models import (
    AdministrativeCase,
    AdministrativeTask,
    CaseStatus,
    TaskStatus,
)

from backend.services.task_service import (
    task_service,
    TaskNotFoundError,
    TaskConflictError,
)


@pytest.fixture
def case():

    first = AdministrativeTask(
        title="Verify requirements",
        description="Review administrative requirements.",
    )

    second = AdministrativeTask(
        title="Prepare declaration",
        description="Prepare the administrative form.",
        dependencies=[first.id],
        status=TaskStatus.BLOCKED,
    )

    return AdministrativeCase(
        situation="Synthetic administrative test case.",
        municipality="Pavia",
        status=CaseStatus.NEEDS_REVIEW,
        tasks=[first, second],
        analysis_notes=[
            "Local requirements remain unverified."
        ],
    )


def test_complete_task(case):

    result = task_service.update_status(
        case,
        case.tasks[0].id,
        TaskStatus.COMPLETED,
    )

    assert result.tasks[0].status == TaskStatus.COMPLETED


def test_completion_unlocks_dependent_task(case):

    task_service.update_status(
        case,
        case.tasks[0].id,
        TaskStatus.COMPLETED,
    )

    assert case.tasks[1].status == TaskStatus.PENDING


def test_cannot_complete_blocked_task(case):

    with pytest.raises(TaskConflictError):

        task_service.update_status(
            case,
            case.tasks[1].id,
            TaskStatus.COMPLETED,
        )


def test_reopen_completed_task(case):

    task_service.update_status(
        case,
        case.tasks[0].id,
        TaskStatus.COMPLETED,
    )

    task_service.update_status(
        case,
        case.tasks[0].id,
        TaskStatus.PENDING,
    )

    assert case.tasks[0].status == TaskStatus.PENDING

    assert case.tasks[1].status == TaskStatus.BLOCKED


def test_cannot_reopen_required_prerequisite(case):

    for task in case.tasks:

        task_service.update_status(
            case,
            task.id,
            TaskStatus.COMPLETED,
        )

    with pytest.raises(TaskConflictError):

        task_service.update_status(
            case,
            case.tasks[0].id,
            TaskStatus.PENDING,
        )


def test_unknown_task(case):

    with pytest.raises(TaskNotFoundError):

        task_service.update_status(
            case,
            "nonexistent-task-id",
            TaskStatus.COMPLETED,
        )


def test_completed_checklist_requires_review(case):

    for task in case.tasks:

        task_service.update_status(
            case,
            task.id,
            TaskStatus.COMPLETED,
        )

    assert all(
        task.status == TaskStatus.COMPLETED
        for task in case.tasks
    )

    assert case.status == CaseStatus.NEEDS_REVIEW