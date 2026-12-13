"""Persisted, strictly typed navigation preferences and user-reported progress."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

Goal = Literal['residence_permit_renewal', 'hospitality', 'residence_change']

class NavigatorAnswers(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    city: str = Field(default='', max_length=80)
    permit: Literal['','student','work','family','other'] = ''
    housing: Literal['','rent','hosted','unresolved'] = ''
    guest: Literal['','non_eu','eu','unsure'] = ''
    registration: Literal['','yes','no','unsure'] = ''
    problem: Literal['','paperwork','legal','language'] = ''
    copies: Literal['','yes','no'] = ''

    @field_validator('city')
    @classmethod
    def municipality_only(cls, value):
        if not all(c.isalpha() or c in " -’'." for c in value):
            raise ValueError('Enter an Italian municipality only, not a street address.')
        return value

class NavigatorProfile(BaseModel):
    model_config = ConfigDict(extra='forbid')
    goal: Goal
    answers: NavigatorAnswers = Field(default_factory=NavigatorAnswers)
    reviewed_steps: list[str] = Field(default_factory=list, max_length=60)
    available_documents: list[str] = Field(default_factory=list, max_length=30)
    approved_document_actions: list[str] = Field(default_factory=list, max_length=20)
    related_case_ids: list[str] = Field(default_factory=list, max_length=8)
    parent_case_id: str | None = None
    evidence_bindings: dict[str,str] = Field(default_factory=dict)
