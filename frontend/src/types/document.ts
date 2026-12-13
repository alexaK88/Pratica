export type FieldStatus =
    | "empty"
    | "filled"
    | "unclear";

export interface DocumentField {
    label: string;
    explanation: string;
    responsible_person: string;
    status: FieldStatus;
    page: number;
}

export interface DocumentAnalysis {
    document_type: string;
    title: string;
    language: string;
    summary: string;

    fields: DocumentField[];
    missing_information: string[];
    warnings: string[];
    requested_actions?: {instruction:string;page:number;evidence:string;date_as_written:string}[];
}

export interface DocumentReport {
    id: string;
    page_count: number;
    analysis: DocumentAnalysis;
    model: string;
    analyzed_at: string;
}

