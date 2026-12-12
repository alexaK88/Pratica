import {
    Circle,
    CheckCircle2,
    LockKeyhole,
    LoaderCircle,
    ExternalLink,
} from "lucide-react";

import type {
    AdministrativeTask,
    OfficialSource,
} from "../../types/case";


interface TaskCardProps {
    task: AdministrativeTask;
    sources: OfficialSource[];
    loading: boolean;
    disabled: boolean;
    onToggle: () => void;
}


export default function TaskCard({
                                     task,
                                     sources,
                                     loading,
                                     disabled,
                                     onToggle,
                                 }: TaskCardProps) {

    const completed = task.status === "completed";
    const blocked = task.status === "blocked";

    return (
        <article
            className={`
                flex gap-4 rounded-xl border p-5
                transition-colors
                ${
                completed
                    ? "bg-pratica-background border-pratica-border"
                    : "bg-white border-pratica-border"
            }
            `}
        >

            <button
                type="button"
                role="checkbox"
                aria-checked={completed}
                aria-label={task.title}
                disabled={disabled || blocked || loading}
                onClick={onToggle}
                className="
                    self-start mt-1
                    text-pratica-accent
                    hover:text-pratica-primary
                    disabled:opacity-40
                    transition-colors
                "
            >
                {loading ? (
                    <LoaderCircle
                        size={23}
                        className="animate-spin"
                    />
                ) : blocked ? (
                    <LockKeyhole size={21} />
                ) : completed ? (
                    <CheckCircle2 size={23} />
                ) : (
                    <Circle size={23} />
                )}
            </button>

            <div className="flex-1 min-w-0">

                <h3
                    className={`
                        font-medium
                        ${
                        completed
                            ? "line-through text-pratica-muted"
                            : ""
                    }
                    `}
                >
                    {task.title}
                </h3>

                <p className="
                    mt-2 text-sm
                    text-pratica-muted leading-relaxed
                ">
                    {task.description}
                </p>

                <p className="
                    mt-3 text-xs capitalize
                    text-pratica-muted
                ">
                    {task.status.replaceAll("_", " ")}
                </p>

                {blocked && (
                    <p className="mt-2 text-xs text-amber-700">
                        Complete the prerequisite tasks first.
                    </p>
                )}

                {task.requires_human_review && (
                    <p className="mt-2 text-xs text-pratica-muted">
                        Requires human verification
                    </p>
                )}

                <div className="mt-3 flex flex-wrap gap-3">

                    {task.source_ids.map(sourceId => {

                        const source = sources.find(
                            item => item.id === sourceId
                        );

                        if (!source) return null;

                        return (
                            <a
                                key={sourceId}
                                href={source.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="
                                    inline-flex items-center gap-1
                                    text-xs text-pratica-accent
                                    hover:underline
                                "
                            >
                                {source.authority}
                                <ExternalLink size={12} />
                            </a>
                        );
                    })}

                </div>

            </div>

        </article>
    );
}