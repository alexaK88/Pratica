import { useRef, useState } from "react";

import {
    FileUp,
    FileText,
    Sparkles,
    LoaderCircle,
    CircleAlert,
} from "lucide-react";

import type { DocumentReport } from "../../types/document";


interface DocumentPanelProps {
    documents: DocumentReport[];
    loading: boolean;
    disabled: boolean;
    error: string;

    onAnalyze: (
        file: File,
        consent: boolean,
    ) => Promise<boolean>;
}


const MAX_FILE_SIZE = 5 * 1024 * 1024;


export default function DocumentPanel({
                                          documents,
                                          loading,
                                          disabled,
                                          error,
                                          onAnalyze,
                                      }: DocumentPanelProps) {

    const inputRef = useRef<HTMLInputElement>(null);

    const [file, setFile] = useState<File | null>(null);
    const [consent, setConsent] = useState(false);
    const [fileError, setFileError] = useState("");

    function handleFileChange(selected?: File) {

        setFile(null);
        setConsent(false);
        setFileError("");

        if (!selected) return;

        if (
            !selected.name.toLowerCase().endsWith(".pdf")
        ) {
            setFileError("Please select a PDF document.");
            return;
        }

        if (selected.size > MAX_FILE_SIZE) {
            setFileError("The PDF exceeds 5 MiB.");
            return;
        }

        setFile(selected);
    }

    async function handleAnalyze() {

        if (!file || !consent || loading || disabled) {
            return;
        }

        const success = await onAnalyze(
            file,
            consent,
        );

        if (success) {
            setFile(null);
            setConsent(false);

            if (inputRef.current) {
                inputRef.current.value = "";
            }
        }
    }

    return (
        <section className="
            mt-6 bg-white rounded-xl p-6
            border border-pratica-border
        ">

            <div className="flex items-center gap-3">

                <FileText
                    size={24}
                    className="text-pratica-accent"
                />

                <h2 className="text-lg font-semibold">
                    Your documents
                </h2>

            </div>

            <p className="mt-2 text-sm text-pratica-muted">
                Upload an administrative form to understand
                its purpose, fields and sections.
            </p>

            <div className="
                mt-5 border-2 border-dashed
                border-pratica-border rounded-xl p-6
                text-center bg-pratica-background
            ">

                <FileUp
                    size={36}
                    className="mx-auto text-pratica-accent"
                />

                <label
                    htmlFor="document-upload"
                    className="block mt-4 font-medium"
                >
                    Select an administrative PDF
                </label>

                <input
                    ref={inputRef}
                    id="document-upload"
                    type="file"
                    accept=".pdf,application/pdf"
                    disabled={loading || disabled}
                    onChange={event =>
                        handleFileChange(
                            event.target.files?.[0]
                        )
                    }
                    className="
                        block mx-auto mt-4 max-w-full
                        text-sm file:mr-3 file:px-4
                        file:py-2 file:rounded-lg
                        file:bg-white file:border
                        file:border-pratica-border
                        file:text-pratica-primary
                    "
                />

                <p className="mt-3 text-xs text-pratica-muted">
                    PDF only · 5 MiB · Maximum 10 pages
                </p>

            </div>

            {file && (

                <div className="mt-4">

                    <label className="
                        flex items-start gap-3
                        text-sm text-pratica-muted
                    ">

                        <input
                            type="checkbox"
                            checked={consent}
                            onChange={event =>
                                setConsent(
                                    event.target.checked
                                )
                            }
                            disabled={loading || disabled}
                            className="
                                mt-1 accent-pratica-primary
                            "
                        />

                        <span>
                            I confirm that this is a blank
                            or synthetic document and agree
                            to its transmission to Gemini
                            for AI analysis.
                        </span>

                    </label>

                    <button
                        type="button"
                        onClick={handleAnalyze}
                        disabled={
                            !consent ||
                            loading ||
                            disabled
                        }
                        className="
                            mt-5 flex items-center gap-2
                            bg-pratica-primary text-white
                            rounded-lg px-5 py-3
                            hover:bg-pratica-accent
                            disabled:opacity-40
                        "
                    >

                        {loading ? (
                            <LoaderCircle
                                size={18}
                                className="animate-spin"
                            />
                        ) : (
                            <Sparkles size={18} />
                        )}

                        {loading
                            ? "Analyzing document..."
                            : "Analyze document"
                        }

                    </button>

                </div>

            )}

            {(fileError || error) && (
                <p
                    role="alert"
                    className="mt-4 text-sm text-red-600"
                >
                    {fileError || error}
                </p>
            )}

            <div className="mt-6 space-y-5">

                {documents.map(report => (

                    <article
                        key={report.id}
                        className="
                            border border-pratica-border
                            rounded-xl p-5
                        "
                    >

                        <h3 className="text-lg font-semibold">
                            {report.analysis.title}
                        </h3>

                        <p className="
                            mt-1 text-xs text-pratica-muted
                        ">
                            {report.page_count} page(s)
                            {" · "}
                            {new Date(
                                report.analyzed_at
                            ).toLocaleDateString()}
                        </p>

                        <h4 className="mt-5 font-medium">
                            What is this document?
                        </h4>

                        <p className="
                            mt-2 text-sm text-pratica-muted
                            leading-relaxed
                        ">
                            {report.analysis.summary}
                        </p>

                        <h4 className="mt-5 font-medium">
                            Understanding the form
                        </h4>

                        {report.analysis.fields.length === 0 && (
                            <p className="
                                mt-2 text-sm text-pratica-muted
                            ">
                                No form fields were identified.
                            </p>
                        )}

                        <div className="mt-3 space-y-3">

                            {report.analysis.fields.map(
                                (field, index) => (

                                    <div
                                        key={index}
                                        className="
                                            rounded-lg p-4
                                            bg-pratica-background
                                        "
                                    >

                                        <div className="
                                            flex flex-wrap
                                            justify-between gap-2
                                        ">

                                            <h5 className="font-medium">
                                                {field.label}
                                            </h5>

                                            <span className="
                                                text-xs
                                                text-pratica-muted
                                            ">
                                                Page {field.page}
                                            </span>

                                        </div>

                                        <p className="
                                            mt-2 text-sm
                                            text-pratica-muted
                                        ">
                                            {field.explanation}
                                        </p>

                                        <p className="
                                            mt-2 text-xs
                                            text-pratica-primary
                                        ">
                                            Who: {field.responsible_person}
                                        </p>

                                        <p className={`
                                            mt-2 text-xs capitalize
                                            ${
                                            field.status === "filled"
                                                ? "text-pratica-accent"
                                                : "text-amber-700"
                                        }
                                        `}>
                                            {field.status}
                                        </p>

                                    </div>

                                )
                            )}

                        </div>

                        {report.analysis.missing_information.length > 0 && (

                            <div className="mt-5">

                                <h4 className="font-medium">
                                    Information to review
                                </h4>

                                <ul className="
                                    mt-2 list-disc pl-5
                                    space-y-1 text-sm
                                    text-pratica-muted
                                ">

                                    {report.analysis.missing_information.map(
                                        (entry, index) => (
                                            <li key={index}>
                                                {entry}
                                            </li>
                                        )
                                    )}

                                </ul>

                            </div>

                        )}

                        <div className="
                            mt-5 rounded-lg bg-amber-50 p-4
                            border border-amber-200
                        ">

                            <div className="
                                flex items-center gap-2
                                text-amber-800
                            ">

                                <CircleAlert size={18} />

                                <h4 className="font-medium">
                                    Review required
                                </h4>

                            </div>

                            <ul className="
                                mt-3 list-disc pl-5
                                space-y-2 text-sm text-amber-900
                            ">

                                <li>
                                    AI interpretation does not
                                    establish document validity
                                    or submission readiness.
                                </li>

                                {report.analysis.warnings.map(
                                    (warning, index) => (
                                        <li key={index}>
                                            {warning}
                                        </li>
                                    )
                                )}

                            </ul>

                        </div>

                    </article>

                ))}

            </div>

        </section>
    );
}