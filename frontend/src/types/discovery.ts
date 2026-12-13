export interface DiscoveredLink {
    title: string;
    url: string;
    evidence_status: string;
}

export interface SourceDiscoveryResult {
    source_id: string;
    url: string;
    accessible: boolean;
    checked_at: string;
    links: DiscoveredLink[];
    error: string | null;
}

