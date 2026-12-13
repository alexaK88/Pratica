import type {
    AdministrativeCase,
    CaseCreate,
    TaskStatus
} from "../types/case";

import type { CaseRefine, ProcedureType } from "../types/case";
import type {
    SourceDiscoveryResult,
} from "../types/discovery";

const API_BASE = "/api";

async function request<T>(
    endpoint: string,
    options?: RequestInit,
): Promise<T> {

    const response = await fetch(
        `${API_BASE}${endpoint}`,
        options,
    );

    if (!response.ok) {
        const error = await response
            .json()
            .catch(() => null);

        throw new Error(
            typeof error?.detail === "string"
                ? error.detail
                : `Request failed (${response.status})`
        );
    }

    return response.json() as Promise<T>;
}

export function createCase(
    data: CaseCreate,
): Promise<AdministrativeCase> {

    return request<AdministrativeCase>("/cases", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
    });
}

export function getCases(
    signal?: AbortSignal,
): Promise<AdministrativeCase[]> {

    return request<AdministrativeCase[]>("/cases", {
        signal,
    });
}

export function getCase(
    caseId: string,
    signal?: AbortSignal,
): Promise<AdministrativeCase> {

    return request<AdministrativeCase>(
        `/cases/${encodeURIComponent(caseId)}`,
        { signal },
    );
}

export function analyzeCase(
    caseId: string,
): Promise<AdministrativeCase> {
    return request<AdministrativeCase>(
        `/cases/${encodeURIComponent(caseId)}/analyze`,
        {
            method: "POST",
        },
    );
}

export function updateTask(
    caseId: string,
    taskId: string,
    status: TaskStatus,
): Promise<AdministrativeCase> {

    return request<AdministrativeCase>(
        `/cases/${encodeURIComponent(caseId)}/tasks/${encodeURIComponent(taskId)}`,
        {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                status,
            }),
        },
    );
}

export function refineCase(
    caseId: string,
    data: CaseRefine,
): Promise<AdministrativeCase> {

    return request<AdministrativeCase>(
        `/cases/${encodeURIComponent(caseId)}/refine`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(data),
        },
    );
}

export function analyzeDocument(
    caseId: string,
    file: File,
    consent: boolean,
): Promise<AdministrativeCase> {

    const formData = new FormData();

    formData.append("file", file);
    formData.append("consent", String(consent));

    return request<AdministrativeCase>(
        `/cases/${encodeURIComponent(caseId)}/documents`,
        {
            method: "POST",
            body: formData,
        },
    );
}

export function discoverSources(
    procedure: ProcedureType,
    municipality: string,
    signal?: AbortSignal,
): Promise<SourceDiscoveryResult[]> {

    const params = new URLSearchParams({
        municipality,
    });

    return request<SourceDiscoveryResult[]>(
        `/knowledge/${encodeURIComponent(procedure)}/discover?${params}`,
        {
            method: "GET",
            signal,
        },
    );
}