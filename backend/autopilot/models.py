"""Restricted, versioned data contracts for synthetic administrative preparation."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from backend.core.document_models import DocumentAnalysis

FactKey = Literal['city','permit','housing','registration','given_name','family_name','problem','copies','guest']
ToolName = Literal['compile_route','find_services','prepare_enquiry','assemble_package']

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class Candidate(Strict):
    key: FactKey
    value: str = Field(min_length=1,max_length=80)
    page: int = Field(ge=1)
    evidence: str = Field(min_length=1,max_length=200)

class AnalyzedDocument(Strict):
    index: int = Field(ge=0,le=2)
    analysis: DocumentAnalysis
    facts: list[Candidate] = Field(default_factory=list,max_length=8)

class BatchAnalysis(Strict):
    documents: list[AnalyzedDocument] = Field(min_length=1,max_length=3)
    tools: list[ToolName] = Field(default_factory=list,max_length=4)

class Confirm(Strict):
    token: str = Field(min_length=20,max_length=100)
    selected_facts: list[str] = Field(default_factory=list,max_length=9)
    selected_actions: list[str] = Field(default_factory=list,max_length=20)
    selected_evidence: list[str] = Field(default_factory=list,max_length=20)
    reviewed: Literal[True]

class Reuse(Strict):
    expected_updated_at: datetime
    wallet_version: int = Field(ge=0)
    keys: list[FactKey] = Field(max_length=6)
    reviewed: Literal[True]

class Forget(Strict):
    wallet_version: int = Field(ge=0)
    keys: list[Literal['city','permit','housing','registration','given_name','family_name']] = Field(min_length=1,max_length=6)
