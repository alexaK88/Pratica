from backend.agents.pratica_agent import pratica_agent
from backend.core.models import AdministrativeCase

from backend.services.workflow_service import (
    apply_analysis,
)


def main():

    case = AdministrativeCase(
        situation=(
            "I am a non-EU student staying temporarily "
            "with a friend in Pavia. We need help with "
            "a declaration of hospitality."
        ),
        municipality="Pavia",
        language="en",
    )

    knowledge, plan = pratica_agent.analyze(case)

    print("\n=== RETRIEVED KNOWLEDGE ===")

    print(
        knowledge.model_dump_json(indent=2)
    )

    print("\n=== AGENT PLAN ===")

    if plan:
        print(
            plan.model_dump_json(indent=2)
        )

    result = apply_analysis(
        case=case,
        knowledge=knowledge,
        plan=plan,
    )

    print("\n=== FINAL ADMINISTRATIVE CASE ===")

    print(
        result.model_dump_json(indent=2)
    )


if __name__ == "__main__":
    main()