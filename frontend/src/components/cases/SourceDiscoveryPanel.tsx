import { useState } from "react";

import {
    Globe,
    Search,
    LoaderCircle,
    ExternalLink,
    CheckCircle2,
    CircleAlert,
    FileText,
} from "lucide-react";

import { discoverSources } from "../../services/api";

import type {
    ProcedureType,
    OfficialSource,
} from "../../types/case";

import type {
    SourceDiscoveryResult,
} from "../../types/discovery";


interface SourceDiscoveryPanelProps {
    procedure: ProcedureType;
    municipality: string;
    sources: OfficialSource[];
}


export default function SourceDiscoveryPanel({
                                                 procedure,
                                                 municipality,
                                                 sources,
                                             }: SourceDiscoveryPanelProps) {

    const [results, setResults] = useState<
        SourceDiscoveryResult[] | null
    >(null);

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function handleDiscovery() {

        if (loading) return;

        setLoading(true);
        setError("");

        try {

            const data = await discoverSources(
                procedure,
                municipality,
            );

            setResults(data);

        } catch (error) {

            setError(
                error instanceof Error
                    ? error.message
                    : "Unable to discover official resources."
            );

        } finally {

            setLoading(false);

        }
    }

    const accessibleCount = results?.filter(
        result => result.accessible
    ).length ?? 0;

    const discoveredCount = results?.reduce(
        (total, result) => total + result.links.length,
        0,
    ) ?? 0;

    return (
        <section className="
            mt-6 bg-white rounded-xl p-6
            border border-pratica-border
        ">

            <div className="flex items-center gap-3">

                <Globe
                    size={24}
                    className="text-pratica-accent"
                />

                <h2 className="text-lg font-semibold">
                    Official resource explorer
                </h2>

            </div>

            <p className="
                mt-2 text-sm text-pratica-muted
                leading-relaxed
            ">
                Explore official websites and discover
                additional resources related to your
                administrative procedure.
            </p>

            <button
                type="button"
                onClick={handleDiscovery}
                disabled={loading}
                className="
                    mt-5 flex items-center gap-2
                    bg-pratica-primary text-white
                    rounded-lg px-5 py-3
                    hover:bg-pratica-accent
                    disabled:opacity-40
                    transition-colors
                "
            >

                {loading ? (
                    <LoaderCircle
                        size={18}
                        className="animate-spin"
                    />
                ) : (
                    <Search size={18} />
                )}

                {loading
                    ? "Exploring official websites..."
                    : results !== null
                        ? "Refresh resources"
                        : "Discover official resources"
                }

            </button>

            {loading && (
                <p
                    role="status"
                    className="mt-3 text-xs text-pratica-muted"
                >
                    Checking registered government sources.
                    Some websites may not respond.
                </p>
            )}

            {error && (
                <p
                    role="alert"
                    className="mt-4 text-sm text-red-600"
                >
                    {error}
                </p>
            )}

            {results !== null && (

                <div className="mt-6">

                    {/* Discovery statistics */}

                    <div className="grid grid-cols-2 gap-3">

                        <div className="
                            rounded-xl p-4
                            bg-pratica-background
                        ">
                            <p className="
                                text-xs text-pratica-muted
                            ">
                                Accessible sources
                            </p>

                            <p className="
                                text-2xl font-semibold mt-2
                            ">
                                {accessibleCount}/{results.length}
                            </p>
                        </div>

                        <div className="
                            rounded-xl p-4
                            bg-pratica-background
                        ">
                            <p className="
                                text-xs text-pratica-muted
                            ">
                                Discovered resources
                            </p>

                            <p className="
                                text-2xl font-semibold mt-2
                            ">
                                {discoveredCount}
                            </p>
                        </div>

                    </div>

                    {results.length === 0 && (
                        <p className="
                            mt-5 text-sm text-pratica-muted
                        ">
                            No registered sources were found
                            for this procedure.
                        </p>
                    )}

                    {/* Source results */}

                    <div className="mt-5 space-y-4">

                        {results.map(result => {

                            const source = sources.find(
                                item =>
                                    item.id === result.source_id
                            );

                            return (
                                <article
                                    key={result.source_id}
                                    className="
                                        rounded-xl p-5 border
                                        border-pratica-border
                                    "
                                >

                                    <div className="
                                        flex items-start gap-3
                                    ">

                                        {result.accessible ? (
                                            <CheckCircle2
                                                size={20}
                                                className="
                                                    text-pratica-accent
                                                    shrink-0
                                                "
                                            />
                                        ) : (
                                            <CircleAlert
                                                size={20}
                                                className="
                                                    text-amber-600
                                                    shrink-0
                                                "
                                            />
                                        )}

                                        <div className="min-w-0">

                                            <h3 className="font-medium">
                                                {source?.authority
                                                    || result.source_id}
                                            </h3>

                                            <a
                                                href={result.url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="
                                                    inline-flex
                                                    items-center gap-1
                                                    text-sm mt-2
                                                    text-pratica-accent
                                                    hover:underline
                                                "
                                            >
                                                {source?.title
                                                    || "Original source"}

                                                <ExternalLink size={13} />
                                            </a>

                                            <p className="
                                                mt-2 text-xs
                                                text-pratica-muted
                                            ">
                                                Checked: {
                                                new Date(
                                                    result.checked_at
                                                ).toLocaleString()
                                            }
                                            </p>

                                            <p className={`
                                                mt-2 text-xs
                                                ${
                                                result.accessible
                                                    ? "text-pratica-accent"
                                                    : "text-amber-700"
                                            }
                                            `}>
                                                {result.accessible
                                                    ? "Source accessible"
                                                    : "Retrieval unsuccessful"
                                                }
                                            </p>

                                        </div>

                                    </div>

                                    {result.error && (
                                        <p className="
                                            mt-4 text-xs
                                            text-amber-700
                                        ">
                                            {result.error}
                                        </p>
                                    )}

                                    {result.accessible &&
                                        result.links.length === 0 && (
                                            <p className="
                                            mt-4 text-sm
                                            text-pratica-muted
                                        ">
                                                No matching related
                                                resources were discovered.
                                            </p>
                                        )}

                                    {result.links.length > 0 && (

                                        <div className="mt-5">

                                            <h4 className="
                                                text-sm font-medium
                                            ">
                                                Related resources
                                            </h4>

                                            <div className="
                                                mt-3 space-y-2
                                            ">

                                                {result.links.map(link => (

                                                    <a
                                                        key={link.url}
                                                        href={link.url}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                        className="
                                                            flex items-center
                                                            gap-3 p-3
                                                            rounded-lg border
                                                            border-pratica-border
                                                            hover:bg-pratica-background
                                                            transition-colors
                                                        "
                                                    >

                                                        <FileText
                                                            size={17}
                                                            className="
                                                                shrink-0
                                                                text-pratica-accent
                                                            "
                                                        />

                                                        <div className="
                                                            flex-1 min-w-0
                                                        ">
                                                            <p className="
                                                                text-sm
                                                                font-medium
                                                                break-words
                                                            ">
                                                                {link.title}
                                                            </p>

                                                            <p className="
                                                                text-xs mt-1
                                                                text-pratica-muted
                                                            ">
                                                                Discovered —
                                                                not reviewed
                                                            </p>
                                                        </div>

                                                        <ExternalLink
                                                            size={15}
                                                            className="shrink-0"
                                                        />

                                                    </a>

                                                ))}

                                            </div>

                                        </div>

                                    )}

                                </article>
                            );
                        })}

                    </div>

                    {/* Evidence warning */}

                    <div className="
                        mt-5 flex items-start gap-3
                        rounded-lg bg-amber-50 p-4
                        border border-amber-200
                    ">

                        <CircleAlert
                            size={18}
                            className="
                                text-amber-700 shrink-0
                            "
                        />

                        <p className="text-sm text-amber-900">
                            Website accessibility does not
                            establish that information is current
                            or applicable to your circumstances.
                            Review newly discovered resources
                            before relying on them.
                        </p>

                    </div>

                </div>

            )}

        </section>
    );
}