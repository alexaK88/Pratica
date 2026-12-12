import { useState } from "react";

import {
    MessageCircle,
    Sparkles,
    LoaderCircle,
    CheckCircle2,
} from "lucide-react";

import type {
    AdministrativeCase,
    ClarificationAnswer,
} from "../../types/case";


interface ClarificationPanelProps {
    item: AdministrativeCase;
    loading: boolean;
    disabled: boolean;
    error: string;

    onSubmit: (
        answers: ClarificationAnswer[],
    ) => Promise<boolean>;
}


export default function ClarificationPanel({
                                               item,
                                               loading,
                                               disabled,
                                               error,
                                               onSubmit,
                                           }: ClarificationPanelProps) {

    const [drafts, setDrafts] = useState<
        Record<string, string>
    >({});

    const answers = item.clarification_questions
        .map(question => ({
            question,
            answer: (drafts[question] || "").trim(),
        }))
        .filter(item => item.answer.length > 0);

    async function handleSubmit() {

        if (
            loading ||
            disabled ||
            answers.length === 0
        ) {
            return;
        }

        const success = await onSubmit(answers);

        if (success) {
            setDrafts({});
        }
    }

    return (
        <section className="
            mt-6 bg-white rounded-xl p-6
            border border-pratica-border
        ">

            <div className="flex items-center gap-3">

                <MessageCircle
                    size={24}
                    className="text-pratica-accent"
                />

                <h2 className="text-lg font-semibold">
                    Help us understand your situation
                </h2>

            </div>

            <p className="mt-2 text-sm text-pratica-muted">
                Answer the questions below to help Pratica
                refine your administrative roadmap.
            </p>

            {item.clarification_questions.length > 0 && (

                <div className="mt-5 space-y-4">

                    {item.clarification_questions.map(
                        (question, index) => (

                            <div
                                key={question}
                                className="
                                    rounded-xl p-4
                                    bg-pratica-background
                                "
                            >

                                <label
                                    htmlFor={`question-${index}`}
                                    className="
                                        block text-sm
                                        font-medium mb-3
                                    "
                                >
                                    {index + 1}. {question}
                                </label>

                                <textarea
                                    id={`question-${index}`}
                                    value={drafts[question] || ""}
                                    onChange={event =>
                                        setDrafts(current => ({
                                            ...current,
                                            [question]:
                                            event.target.value,
                                        }))
                                    }
                                    placeholder="Your answer..."
                                    maxLength={1000}
                                    rows={3}
                                    disabled={loading || disabled}
                                    className="
                                        w-full bg-white
                                        rounded-lg p-3
                                        border border-pratica-border
                                        outline-none
                                        focus:ring-2
                                        focus:ring-pratica-accent/30
                                        text-sm resize-y
                                    "
                                />

                            </div>
                        )
                    )}

                    <p className="text-xs text-pratica-muted">
                        Do not include passport numbers,
                        identification numbers, credentials
                        or sensitive document contents.
                        Answers are sent to the AI provider.
                    </p>

                    <button
                        type="button"
                        onClick={handleSubmit}
                        disabled={
                            loading ||
                            disabled ||
                            answers.length === 0
                        }
                        className="
                            flex items-center gap-2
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
                            <Sparkles size={18} />
                        )}

                        {loading
                            ? "Refining your roadmap..."
                            : "Update my roadmap"
                        }

                    </button>

                </div>

            )}

            {error && (
                <p
                    role="alert"
                    className="mt-4 text-sm text-red-600"
                >
                    {error}
                </p>
            )}

            {item.clarification_history.length > 0 && (

                <div className="
                    mt-6 pt-6
                    border-t border-pratica-border
                ">

                    <h3 className="font-medium">
                        Your previous answers
                    </h3>

                    <div className="mt-4 space-y-3">

                        {item.clarification_history.map(
                            (entry, index) => (

                                <article
                                    key={index}
                                    className="
                                        flex gap-3
                                        border border-pratica-border
                                        rounded-lg p-4
                                    "
                                >

                                    <CheckCircle2
                                        size={18}
                                        className="
                                            text-pratica-accent
                                            shrink-0 mt-1
                                        "
                                    />

                                    <div className="min-w-0">

                                        <p className="
                                            text-sm font-medium
                                        ">
                                            {entry.question}
                                        </p>

                                        <p className="
                                            mt-2 text-sm
                                            text-pratica-muted
                                            whitespace-pre-wrap
                                            break-words
                                        ">
                                            {entry.answer}
                                        </p>

                                    </div>

                                </article>
                            )
                        )}

                    </div>

                </div>

            )}

            {item.clarification_questions.length === 0 && (
                <p className="mt-4 text-sm text-pratica-accent">
                    No additional questions at the moment.
                    Outstanding administrative requirements
                    may still need verification.
                </p>
            )}

        </section>
    );
}