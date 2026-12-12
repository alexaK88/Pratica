import { useEffect, useState } from "react";
import { FolderOpen, Plus, ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";

import { getCases } from "../services/api";
import type { AdministrativeCase } from "../types/case";

export default function CasesPage() {

    const [cases, setCases] =
        useState<AdministrativeCase[]>([]);

    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        const controller = new AbortController();

        getCases(controller.signal)
            .then(setCases)
            .catch(error => {
                if (!controller.signal.aborted) {
                    setError(error.message);
                }
            })
            .finally(() => {
                if (!controller.signal.aborted) {
                    setLoading(false);
                }
            });

        return () => controller.abort();

    }, []);

    return (
        <main className="max-w-5xl mx-auto px-6 py-12">

            <div className="flex flex-wrap items-center
                            justify-between gap-4">

                <h1 className="text-3xl font-semibold">
                    My procedures
                </h1>

                <Link
                    to="/"
                    className="flex items-center gap-2
                               bg-pratica-primary text-white
                               rounded-lg px-4 py-3 text-sm"
                >
                    <Plus size={18} />
                    New procedure
                </Link>

            </div>

            <p className="mt-2 text-pratica-muted">
                Manage your administrative cases and track
                their progress.
            </p>

            {loading && (
                <p className="mt-8">
                    Loading procedures...
                </p>
            )}

            {error && (
                <p role="alert" className="mt-8 text-red-600">
                    {error}
                </p>
            )}

            {!loading && !error && cases.length === 0 && (
                <div className="mt-8 bg-white rounded-xl
                                border border-pratica-border
                                flex flex-col items-center
                                text-center py-16 px-6">

                    <FolderOpen
                        size={48}
                        strokeWidth={1.3}
                        className="text-pratica-accent"
                    />

                    <h2 className="font-semibold mt-5">
                        No procedures yet
                    </h2>

                    <p className="text-sm mt-2
                                  text-pratica-muted">
                        Create your first administrative case.
                    </p>

                </div>
            )}

            <section className="mt-8 space-y-4">

                {cases.map(item => (
                    <Link
                        key={item.id}
                        to={`/cases/${item.id}`}
                        className="flex items-center gap-4
                                   bg-white p-5 rounded-xl
                                   border border-pratica-border
                                   hover:border-pratica-accent
                                   transition-colors"
                    >
                        <FolderOpen
                            className="text-pratica-accent shrink-0"
                            size={25}
                        />

                        <div className="flex-1 min-w-0">
                            <h2 className="font-semibold capitalize">
                                {item.procedure === "unknown"
                                    ? "Administrative case"
                                    : item.procedure.replaceAll("_", " ")}
                            </h2>

                            <p className="text-sm mt-1
                                          text-pratica-muted truncate">
                                {item.situation}
                            </p>

                            <p className="text-xs mt-2
                                          text-pratica-muted">
                                {item.municipality}
                                {" · "}
                                {new Date(
                                    item.created_at
                                ).toLocaleDateString()}
                            </p>
                        </div>

                        <span className="text-xs capitalize
                                         text-pratica-primary">
                            {item.status.replaceAll("_", " ")}
                        </span>

                        <ChevronRight
                            size={18}
                            className="text-pratica-muted shrink-0"
                        />

                    </Link>
                ))}

            </section>

        </main>
    );
}