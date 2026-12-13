from backend.core.models import (
    AdministrativeCase,
    CaseStatus,
    TaskStatus,
)


class TaskNotFoundError(Exception):
    pass


class TaskConflictError(Exception):
    pass


class TaskService:

    def update_status(
        self,
        case: AdministrativeCase,
        task_id: str,
        status: TaskStatus,
    ) -> AdministrativeCase:

        tasks_by_id = {
            task.id: task
            for task in case.tasks
        }

        task = tasks_by_id.get(task_id)

        if task is None:
            raise TaskNotFoundError(
                "Task not found."
            )

        if case.status in {
            CaseStatus.CREATED,
            CaseStatus.READY_FOR_SUBMISSION,
            CaseStatus.COMPLETED,
        }:
            raise TaskConflictError(
                "Tasks cannot be updated in the current case state."
            )

        if status == TaskStatus.BLOCKED:
            raise TaskConflictError(
                "Blocked status is controlled by workflow dependencies."
            )

        if task.status == status:
            return case

        if status in {
            TaskStatus.IN_PROGRESS,
            TaskStatus.COMPLETED,
        }:

            for dependency_id in task.dependencies:

                dependency = tasks_by_id.get(
                    dependency_id
                )

                if (
                    dependency is None
                    or dependency.status != TaskStatus.COMPLETED
                ):
                    raise TaskConflictError(
                        "Complete the prerequisite tasks first."
                    )

        # Prevent reopening a prerequisite that is already
        # required by another active or completed task.

        if (
            task.status == TaskStatus.COMPLETED
            and status != TaskStatus.COMPLETED
        ):

            for dependent in case.tasks:

                if (
                    task.id in dependent.dependencies
                    and dependent.status in {
                        TaskStatus.IN_PROGRESS,
                        TaskStatus.COMPLETED,
                    }
                ):
                    raise TaskConflictError(
                        "Reopen the dependent tasks first."
                    )

        task.status = status

        self.refresh_dependencies(case)
        self.refresh_case_status(case)

        return case

    def refresh_dependencies(
        self,
        case: AdministrativeCase,
    ) -> None:

        completed_ids = {
            task.id
            for task in case.tasks
            if task.status == TaskStatus.COMPLETED
        }

        for task in case.tasks:

            if task.status not in {
                TaskStatus.PENDING,
                TaskStatus.BLOCKED,
            }:
                continue

            dependencies_met = all(
                dependency_id in completed_ids
                for dependency_id in task.dependencies
            )

            task.status = (
                TaskStatus.PENDING
                if dependencies_met
                else TaskStatus.BLOCKED
            )

    def refresh_case_status(
        self,
        case: AdministrativeCase,
    ) -> None:

        requires_review = (
            bool(case.analysis_notes)
            or bool(case.clarification_questions)
            or any(
                task.requires_human_review
                for task in case.tasks
            )
        )

        if requires_review:
            case.status = CaseStatus.NEEDS_REVIEW

        else:
            case.status = CaseStatus.IN_PROGRESS


task_service = TaskService()