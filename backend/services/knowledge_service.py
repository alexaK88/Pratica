import json

from pathlib import Path
from functools import lru_cache

from pydantic import TypeAdapter

from backend.core.models import ProcedureType

from backend.core.knowledge import (
    KnowledgeSource,
    ProcedureKnowledge,
    SourceScope,
)


SOURCE_DIRECTORY = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "sources"
)


class KnowledgeService:

    @lru_cache(maxsize=1)
    def load_sources(self) -> tuple[KnowledgeSource, ...]:

        sources: list[KnowledgeSource] = []

        adapter = TypeAdapter(list[KnowledgeSource])

        for path in sorted(
            SOURCE_DIRECTORY.glob("*.json")
        ):
            with path.open(encoding="utf-8") as file:
                payload = json.load(file)

            sources.extend(
                adapter.validate_python(payload)
            )

        source_ids = [source.id for source in sources]

        if len(source_ids) != len(set(source_ids)):
            raise ValueError(
                "Duplicate knowledge source identifiers."
            )

        return tuple(sources)

    def get_knowledge(
        self,
        procedure: ProcedureType,
        municipality: str,
    ) -> ProcedureKnowledge:

        normalized_municipality = (
            municipality.strip().casefold()
        )

        matching_sources = []

        for source in self.load_sources():

            if source.procedure != procedure:
                continue

            if source.scope == SourceScope.NATIONAL:
                matching_sources.append(
                    source.model_copy(deep=True)
                )

            elif (
                source.scope == SourceScope.LOCAL
                and source.municipality
                and source.municipality.casefold()
                == normalized_municipality
            ):
                matching_sources.append(
                    source.model_copy(deep=True)
                )

        unresolved_questions = []

        if not matching_sources:
            unresolved_questions.append(
                "This procedure is not currently "
                "covered by the knowledge base."
            )

        elif procedure == ProcedureType.HOSPITALITY:
            unresolved_questions.extend([
                "Does Article 7 apply to the user's "
                "specific circumstances?",

                "What is the current submission channel "
                "for the relevant local authority?",

                "Which official form is currently accepted?",

                "Which supporting documents are required?",

                "Is an appointment necessary?"
            ])

        elif procedure == ProcedureType.RESIDENCE_PERMIT_RENEWAL:
            unresolved_questions.extend([
                "What type of residence permit does the user hold?",
                "When does the existing permit expire?",
                "Which renewal requirements apply to this permit category?",
                "What are the current local appointment arrangements?",
            ])

        elif procedure == ProcedureType.RESIDENCE_CHANGE:
            unresolved_questions.extend([
                "Is the user already registered in ANPR?",
                "Is this a change of residence or first-time registration?",
                "What is the user's housing arrangement?",
                "Which supporting documents apply?",
                "Which submission channel is currently appropriate?",
            ])

        return ProcedureKnowledge(
            procedure=procedure,
            municipality=municipality.strip(),
            supported=bool(matching_sources),
            local_guidance_verified=False,
            sources=matching_sources,
            unresolved_questions=unresolved_questions,
        )

    def reload_sources(self) -> None:

        self.load_sources.cache_clear()


knowledge_service = KnowledgeService()