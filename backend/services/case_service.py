from backend.core.models import (
    AdministrativeCase,
    CaseCreate,
)

from backend.storage import database
from backend.agents.pratica_agent import pratica_agent
from backend.services.workflow_service import apply_analysis
from backend.core.models import CaseStatus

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

        if case.status != CaseStatus.CREATED:
            return case

        knowledge, plan = pratica_agent.analyze(case)

        analyzed_case = apply_analysis(
            case=case,
            knowledge=knowledge,
            plan=plan,
        )

        return database.save_case(analyzed_case)


case_service = CaseService()