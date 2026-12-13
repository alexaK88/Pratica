from backend.core.models import (
    AdministrativeCase,
    CaseCreate,
)

from backend.core.models import CaseRefine

from backend.services.refinement_service import (
    RefinementConflictError,
    prepare_refinement,
    apply_refinement,
)

from backend.storage import database
from backend.agents.pratica_agent import pratica_agent
from backend.services.workflow_service import apply_analysis
from backend.core.models import CaseStatus, TaskStatus
from backend.services.task_service import task_service


class CaseService:

    def create_case(
        self,
        request: CaseCreate,
    ) -> AdministrativeCase:

        case = AdministrativeCase(
            **request.model_dump()
        )

        return database.save_case(case)

    def get_case(
        self,
        case_id: str,
    ) -> AdministrativeCase | None:

        return database.get_case(case_id)

    def list_cases(self) -> list[AdministrativeCase]:

        return database.list_cases()

    def analyze_case(
        self,
        case: AdministrativeCase,
    ) -> AdministrativeCase:

        if case.navigator_profile is not None or case.status != CaseStatus.CREATED:
            return case

        knowledge, plan = pratica_agent.analyze(case)

        analyzed_case = apply_analysis(
            case=case,
            knowledge=knowledge,
            plan=plan,
        )

        return database.save_case(analyzed_case)

    def update_task(
        self,
        case_id: str,
        task_id: str,
        status: TaskStatus,
    ) -> AdministrativeCase | None:

        return database.update_case(
            case_id=case_id,
            updater=lambda case: self._update_legacy_task(case, task_id, status),
        )

    def _update_legacy_task(self, case, task_id, status):
        if case.navigator_profile is not None:
            from backend.services.task_service import TaskConflictError
            raise TaskConflictError('Use the Navigator workspace to update this task.')
        return task_service.update_status(case=case, task_id=task_id, status=status)

    def refine_case(
        self,
        case_id: str,
        request: CaseRefine,
    ) -> AdministrativeCase | None:

        case = database.get_case(case_id)

        if case is None:
            return None

        if case.navigator_profile is not None:
            raise RefinementConflictError('Use the Navigator workspace to refine this case.')

        working_case = prepare_refinement(
            case=case,
            request=request,
        )

        knowledge, plan = pratica_agent.refine(
            working_case
        )

        refined_case = apply_refinement(
            case=working_case,
            knowledge=knowledge,
            plan=plan,
        )

        def commit_refinement(
            current: AdministrativeCase,
        ) -> AdministrativeCase:

            if current.updated_at != request.expected_updated_at:
                raise RefinementConflictError(
                    "The case changed during analysis. "
                    "Refresh and try again."
                )

            return refined_case

        return database.update_case(
            case_id=case_id,
            updater=commit_refinement,
        )


case_service = CaseService()