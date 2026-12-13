import {useEffect, useState} from "react";
import {Link, useParams} from "react-router-dom";

import {
    ArrowLeft,
    MapPin,
    Sparkles,
    LoaderCircle,
    ClipboardList,
    CircleAlert,
    ExternalLink,
} from "lucide-react";

import {
    getCase,
    analyzeCase,
    updateTask,
    refineCase,
} from "../services/api";

import type {
    AdministrativeCase,
    ProcedureType,
    AdministrativeTask
} from "../types/case";

import ClarificationPanel from
        "../components/cases/ClarificationPanel";

import type { ClarificationAnswer } from "../types/case";

import TaskCard from "../components/cases/TaskCard";

import DocumentPanel from
        "../components/cases/DocumentPanel";

import { analyzeDocument } from "../services/api";

const PROCEDURE_TITLES: Record<ProcedureType, string> = {
    unknown: "Administrative case",
    hospitality: "Declaration of hospitality",
    residence_permit_renewal: "Residence permit renewal",
    residence_change: "Change of residence",
};
import SourceDiscoveryPanel from "../components/cases/SourceDiscoveryPanel";

export default function CaseDetailPage() {
    const {caseId} = useParams<{ caseId: string }>();

    const [item, setItem] =
        useState<AdministrativeCase | null>(null);
    const [updatingTaskId, setUpdatingTaskId] =
        useState<string | null>(null);

    const [taskError, setTaskError] = useState("");

    const [loading, setLoading] = useState(true);
    const [analyzing, setAnalyzing] = useState(false);

    const [error, setError] = useState("");
    const [analysisError, setAnalysisError] = useState("");
    const [refining, setRefining] = useState(false);

    const [refinementError, setRefinementError] =
        useState("");
    const [documentAnalyzing, setDocumentAnalyzing] =
        useState(false);

    const [documentError, setDocumentError] =
        useState("");

    useEffect(() => {
        if (!caseId) {
            setError("Missing case identifier.");
            setLoading(false);
            return;
        }

        const controller = new AbortController();

        setLoading(true);
        setError("");
        setItem(null);

        getCase(caseId, controller.signal)
            .then(data => {
                if (!controller.signal.aborted) {
                    setItem(data);
                }
            })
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

    }, [caseId]);

    async function handleAnalyze() {
        if (!caseId || analyzing) return;

        setAnalyzing(true);
        setAnalysisError("");

        try {
            const updated = await analyzeCase(caseId);

            setItem(updated);

        } catch (error) {
            setAnalysisError(
                error instanceof Error
                    ? error.message
                    : "Unable to analyze the procedure."
            );
        } finally {
            setAnalyzing(false);
        }
    }

    async function handleTaskToggle(
        task: AdministrativeTask,
    ) {

        if (!caseId || refining || updatingTaskId !== null) {
            return;
        }

        const nextStatus =
            task.status === "completed"
                ? "pending"
                : "completed";

        setUpdatingTaskId(task.id);
        setTaskError("");

        try {

            const updated = await updateTask(
                caseId,
                task.id,
                nextStatus,
            );

            setItem(current =>
                current?.id === updated.id
                    ? updated
                    : current
            );

        } catch (error) {

            setTaskError(
                error instanceof Error
                    ? error.message
                    : "Unable to update the task."
            );

        } finally {

            setUpdatingTaskId(null);

        }
    }

    async function handleDocumentAnalysis(
        file: File,
        consent: boolean,
    ): Promise<boolean> {

        if (
            !caseId ||
            documentAnalyzing ||
            refining ||
            updatingTaskId !== null ||
            analyzing
        ) {
            return false;
        }

        setDocumentAnalyzing(true);
        setDocumentError("");

        try {

            const updated = await analyzeDocument(
                caseId,
                file,
                consent,
            );

            setItem(current =>
                current?.id === updated.id
                    ? updated
                    : current
            );

            return true;

        } catch (error) {

            setDocumentError(
                error instanceof Error
                    ? error.message
                    : "Unable to analyze the document."
            );

            return false;

        } finally {

            setDocumentAnalyzing(false);

        }
    }

    async function handleRefinement(
        answers: ClarificationAnswer[],
    ): Promise<boolean> {

        if (
            !caseId ||
            !item ||
            refining ||
            updatingTaskId !== null
        ) {
            return false;
        }

        setRefining(true);
        setRefinementError("");

        try {

            const updated = await refineCase(
                caseId,
                {
                    answers,
                    expected_updated_at: item.updated_at,
                },
            );

            setItem(current =>
                current?.id === updated.id
                    ? updated
                    : current
            );

            return true;

        } catch (error) {

            setRefinementError(
                error instanceof Error
                    ? error.message
                    : "Unable to refine the roadmap."
            );

            return false;

        } finally {

            setRefining(false);

        }
    }

    if (loading) {
        return (
            <main className="p-10 flex items-center gap-3">
                <LoaderCircle className="animate-spin"/>
                Loading procedure...
            </main>
        );
    }

    if (error || !item) {
        return (
            <main className="p-10">
                <p role="alert" className="text-red-600">
                    {error || "Procedure not found."}
                </p>

                <Link to="/cases" className="underline">
                    Return to procedures
                </Link>
            </main>
        );
    }

    const completedTasks = item.tasks.filter(
        task => task.status === "completed"
    ).length;

    const progress = item.tasks.length
        ? completedTasks / item.tasks.length * 100
        : 0;

    return (
        <main className="max-w-5xl mx-auto px-6 py-10">

            <Link
                to="/cases"
                className="flex items-center gap-2
                           text-sm text-pratica-muted mb-8"
            >
                <ArrowLeft size={17}/>
                My procedures
            </Link>

            {/* Case header */}

            <div className="flex flex-wrap items-center
                            justify-between gap-4">

                <h1 className="text-3xl font-semibold">
                    {PROCEDURE_TITLES[item.procedure]}
                </h1>

                <span className="rounded-full px-3 py-1
                                 bg-pratica-primary/10
                                 text-pratica-primary
                                 text-sm capitalize">
                    {item.status.replaceAll("_", " ")}
                </span>

            </div>

            <div className="flex items-center gap-2 mt-3
                            text-sm text-pratica-muted">
                <MapPin size={16}/>
                {item.municipality}, Italy
            </div>

            {/* Original situation */}

            <section className="mt-8 bg-white p-6 rounded-xl
                                border border-pratica-border">

                <h2 className="font-semibold mb-3">
                    Your situation
                </h2>

                <p className="text-pratica-muted
                              leading-relaxed
                              whitespace-pre-wrap break-words">
                    {item.situation}
                </p>

            </section>

            {/* Agent analysis */}

            {item.status === "created" && (
                <section className="mt-6 bg-white rounded-xl
                                    border border-pratica-border p-6">

                    <div className="flex items-center gap-3">
                        <Sparkles
                            size={24}
                            className="text-pratica-accent"
                        />

                        <h2 className="font-semibold">
                            Your personal administrative agent
                        </h2>
                    </div>

                    <p className="mt-3 text-sm text-pratica-muted">
                        Pratica will identify the relevant
                        procedure, consult available official
                        guidance and prepare your roadmap.
                    </p>

                    <p className="mt-3 text-xs text-pratica-muted">
                        Your situation will be processed by an
                        external AI provider. Do not include
                        sensitive personal information.
                    </p>

                    <button
                        onClick={handleAnalyze}
                        disabled={analyzing}
                        className="mt-5 flex items-center gap-2
                                   bg-pratica-primary text-white
                                   rounded-lg px-5 py-3
                                   hover:bg-pratica-accent
                                   disabled:opacity-50"
                    >
                        {analyzing
                            ? <LoaderCircle
                                size={18}
                                className="animate-spin"
                            />
                            : <Sparkles size={18}/>
                        }

                        {analyzing
                            ? "Analyzing your situation..."
                            : "Analyze my situation"
                        }

                    </button>

                    {analyzing && (
                        <p role="status"
                           className="mt-3 text-sm
                                      text-pratica-muted">
                            Identifying the procedure and
                            consulting administrative evidence.
                        </p>
                    )}

                    {analysisError && (
                        <p role="alert"
                           className="mt-3 text-sm text-red-600">
                            {analysisError}
                        </p>
                    )}

                </section>
            )}

            {/* Statistics */}

            <section className="grid grid-cols-2 gap-4 mt-6">

                <div className="bg-white rounded-xl p-5
                                border border-pratica-border">

                    <p className="text-sm text-pratica-muted">
                        Tasks completed
                    </p>

                    <p className="text-3xl font-semibold mt-2">
                        {completedTasks}/{item.tasks.length}
                    </p>

                </div>

                <div className="bg-white rounded-xl p-5
                                border border-pratica-border">

                    <p className="text-sm text-pratica-muted">
                        Official sources
                    </p>

                    <p className="text-3xl font-semibold mt-2">
                        {item.sources.length}
                    </p>

                </div>

            </section>

            {item.status !== "created" &&
                item.procedure !== "unknown" && (

                    <SourceDiscoveryPanel
                        key={`${item.id}:${item.procedure}:${item.municipality}`}
                        procedure={item.procedure}
                        municipality={item.municipality}
                        sources={item.sources}
                    />

                )}

            {/* Administrative roadmap */}

            <section className="mt-6 bg-white rounded-xl p-6
                                border border-pratica-border">

                <h2 className="text-lg font-semibold">
                    Your administrative roadmap
                </h2>

                {item.tasks.length > 0 && (
                    <div className="mt-4">

                        <div className="flex justify-between
                                        text-xs text-pratica-muted mb-2">
                            <span>Procedure progress</span>
                            <span>{Math.round(progress)}%</span>
                        </div>

                        <div
                            role="progressbar"
                            aria-label="Task completion"
                            aria-valuenow={Math.round(progress)}
                            aria-valuemin={0}
                            aria-valuemax={100}
                            className="h-2 rounded-full
                                       bg-pratica-background
                                       overflow-hidden"
                        >
                            <div
                                className="h-full bg-pratica-accent
                                           rounded-full transition-all"
                                style={{width: `${progress}%`}}
                            />
                        </div>

                    </div>
                )}

                {item.tasks.length > 0 &&
                    completedTasks === item.tasks.length && (

                        <div className="
        mt-5 rounded-xl
        border border-pratica-border
        bg-pratica-background p-4
    ">
                            <h3 className="font-medium text-pratica-primary">
                                All roadmap tasks completed
                            </h3>

                            <p className="mt-2 text-sm text-pratica-muted">
                                You have completed your current checklist.
                                Review any outstanding administrative
                                requirements before submitting your
                                declaration or application.
                            </p>
                        </div>

                    )}

                {item.tasks.length === 0 ? (

                    <div className="py-12 flex flex-col
                                    items-center text-center">

                        <ClipboardList
                            size={42}
                            className="text-pratica-accent"
                        />

                        <p className="mt-4 font-medium">
                            No tasks generated
                        </p>

                        <p className="mt-2 text-sm text-pratica-muted">
                            {item.status === "created"
                                ? "Analyze your situation to generate a roadmap."
                                : "A supported roadmap could not be generated for this case."
                            }
                        </p>

                    </div>

                ) : (

                    <div className="mt-6 space-y-3">

                        {item.tasks.map(task => (
                            <TaskCard
                                key={task.id}
                                task={task}
                                sources={item.sources}
                                loading={updatingTaskId === task.id}
                                disabled={
                                documentAnalyzing ||
                                refining ||
                                    updatingTaskId !== null ||
                                    item.status === "created" ||
                                    item.status === "ready_for_submission" ||
                                    item.status === "completed"
                                }
                                onToggle={() => handleTaskToggle(task)}
                            />
                        ))}

                        {taskError && (
                            <p
                                role="alert"
                                className="mt-4 text-sm text-red-600"
                            >
                                {taskError}
                            </p>
                        )}

                    </div>

                )}

            </section>

            {/* Clarification questions */}

            {(
                item.clarification_questions.length > 0 ||
                item.clarification_history.length > 0
            ) && (

                <ClarificationPanel
                    key={item.id}
                    item={item}
                    loading={refining}
                    disabled={updatingTaskId !== null || documentAnalyzing}
                    error={refinementError}
                    onSubmit={handleRefinement}
                />

            )}

            {/* Unresolved information */}

            {item.analysis_notes.length > 0 && (

                <section className="mt-6 rounded-xl p-6
                                    bg-amber-50 border
                                    border-amber-200">

                    <div className="flex items-center gap-2">

                        <CircleAlert
                            size={21}
                            className="text-amber-700"
                        />

                        <h2 className="font-semibold text-amber-900">
                            Information requiring verification
                        </h2>

                    </div>

                    <ul className="mt-4 space-y-2 list-disc
                                   pl-5 text-sm text-amber-900">

                        {item.analysis_notes.map((note, index) => (
                            <li key={index}>{note}</li>
                        ))}

                    </ul>

                </section>

            )}

            {(
                item.status === "needs_review" ||
                item.status === "in_progress" ||
                item.documents.length > 0
            ) && (

                <DocumentPanel
                    key={item.id}
                    documents={item.documents}
                    loading={documentAnalyzing}
                    disabled={
                        refining ||
                        analyzing ||
                        updatingTaskId !== null ||
                        item.status === "completed" ||
                        item.status === "ready_for_submission"
                    }
                    error={documentError}
                    onAnalyze={handleDocumentAnalysis}
                />

            )}

            {/* Official sources */}

            {item.sources.length > 0 && (

                <section className="mt-6 bg-white rounded-xl p-6
                                    border border-pratica-border">

                    <h2 className="text-lg font-semibold">
                        Official sources
                    </h2>

                    <p className="mt-2 text-sm text-pratica-muted">
                        Curated evidence used during the analysis.
                    </p>

                    <div className="mt-5 space-y-4">

                        {item.sources.map(source => (

                            <article
                                key={source.id}
                                className="border border-pratica-border
                                           rounded-lg p-4"
                            >

                                <div className="flex flex-wrap
                                                justify-between gap-2">

                                    <p className="text-xs font-medium
                                                  text-pratica-accent">
                                        {source.authority}
                                    </p>

                                    <span className="text-xs capitalize
                                                     text-pratica-muted">
                                        {source.evidence_status}
                                    </span>

                                </div>

                                <a
                                    href={source.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-center gap-2
                                               mt-2 font-medium
                                               hover:underline"
                                >
                                    {source.title}

                                    <ExternalLink
                                        size={15}
                                        className="shrink-0"
                                    />
                                </a>

                                <p className="mt-2 text-xs
                                              text-pratica-muted">

                                    {source.jurisdiction}

                                    {source.checked_on &&
                                        ` · Checked ${source.checked_on}`
                                    }

                                </p>

                                {source.limitations.length > 0 && (

                                    <ul className="mt-3 text-xs
                                                   text-pratica-muted
                                                   list-disc pl-4 space-y-1">

                                        {source.limitations.map(
                                            (limitation, index) => (
                                                <li key={index}>
                                                    {limitation}
                                                </li>
                                            )
                                        )}

                                    </ul>

                                )}

                            </article>

                        ))}

                    </div>

                </section>

            )}

        </main>
    );
}

