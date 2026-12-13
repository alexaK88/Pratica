import type { Profile } from "./navigator";
import type { DocumentReport } from "./document";

export type ProcedureType =
    | "unknown"
    | "hospitality"
    | "residence_permit_renewal"
    | "residence_change";

export type CaseStatus =
    | "created"
    | "in_progress"
    | "needs_review"
    | "ready_for_submission"
    | "completed";

export type TaskStatus =
    | "pending"
    | "blocked"
    | "in_progress"
    | "completed";

export interface OfficialSource {
    id: string;
    title: string;
    authority: string;
    url: string;
    jurisdiction: string;
    retrieved_at: string;
}

export interface AdministrativeTask {
    id: string;
    title: string;
    description: string;
    status: TaskStatus;
    dependencies: string[];
    source_ids: string[];
    deadline: string | null;
    requires_human_review: boolean;
}

export interface AdministrativeCase {
    id: string;
    situation: string;
    municipality: string;
    language: string;
    procedure: ProcedureType;
    status: CaseStatus;
    tasks: AdministrativeTask[];
    sources: OfficialSource[];
    created_at: string;
    updated_at: string;
    clarification_questions: string[];
    analysis_notes: string[];
    clarification_history: ClarificationAnswer[];
    documents: DocumentReport[];
    navigator_profile?: Profile | null;
}

export interface CaseCreate {
    situation: string;
    municipality: string;
    language: string;
}

export interface OfficialSource {
    id: string;
    title: string;
    authority: string;
    url: string;
    jurisdiction: string;

    retrieved_at: string;
    checked_on: string | null;

    evidence_status: string;
    limitations: string[];
}

export interface ClarificationAnswer {
    question: string;
    answer: string;
}

export interface CaseRefine {
    answers: ClarificationAnswer[];
    expected_updated_at: string;
}