import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { createCase } from "../services/api";

import {
    ArrowRight,
    FileBadge,
    House,
    HeartPulse,
    GraduationCap,
    ShieldCheck,
} from "lucide-react";

const procedures = [
    {
        title: "Residence permits",
        description: "Applications, renewals and documentation",
        icon: FileBadge,
        prompt: "I need help renewing my residence permit.",
    },
    {
        title: "Housing & relocation",
        description: "Residence registration and hospitality",
        icon: House,
        prompt: "I need help with a declaration of hospitality.",
    },
    {
        title: "Healthcare",
        description: "Healthcare registration and public services",
        icon: HeartPulse,
        prompt: "I need help registering with the Italian healthcare system.",
    },
    {
        title: "Education",
        description: "University and student administration",
        icon: GraduationCap,
        prompt: "I need help with university administration.",
    },
];

export default function HomePage() {
    const [situation, setSituation] = useState("");
    const [municipality, setMunicipality] = useState("");
    const navigate = useNavigate();

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function handleSubmit(
        event: FormEvent<HTMLFormElement>
    ) {
        event.preventDefault();

        if (
            loading ||
            situation.trim().length < 10 ||
            !municipality.trim()
        ) {
            return;
        }

        setLoading(true);
        setError("");

        try {
            const createdCase = await createCase({
                situation: situation.trim(),
                municipality: municipality.trim(),
                language: "en",
            });

            navigate(`/cases/${createdCase.id}`);

        } catch (error) {
            setError(
                error instanceof Error
                    ? error.message
                    : "Unable to create the procedure."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <main className="max-w-5xl mx-auto px-6 py-12 md:py-16">

            <section className="max-w-3xl">
                <p className="text-xs font-semibold tracking-widest
                              text-pratica-accent mb-4">
                    YOUR PERSONAL ADMINISTRATIVE ASSISTANT
                </p>

                <h1 className="text-4xl md:text-5xl font-semibold
                               tracking-tight leading-tight">
                    Bureaucracy, made human.
                </h1>

                <p className="mt-5 text-lg text-pratica-muted
                              leading-relaxed">
                    Navigate public services with confidence.
                    Understand what you need, prepare your
                    documents and manage every step in one place.
                </p>
            </section>

            <form
                onSubmit={handleSubmit}
                className="mt-10 bg-white rounded-2xl
                           border border-pratica-border
                           p-6 shadow-sm"
            >
                <label
                    htmlFor="situation"
                    className="block text-lg font-semibold mb-4"
                >
                    What do you need help with?
                </label>

                <textarea
                    id="situation"
                    value={situation}
                    onChange={(event) => {
                        setSituation(event.target.value);
                        setError("");
                    }}
                    placeholder="Describe your situation in your own words..."
                    rows={4}
                    required
                    minLength={10}
                    maxLength={5000}
                    className="w-full resize-y rounded-xl
                               bg-pratica-background p-4
                               outline-none
                               focus:ring-2
                               focus:ring-pratica-accent/30"
                />

                <div className="mt-4">
                    <label
                        htmlFor="municipality"
                        className="block text-sm font-medium mb-2"
                    >
                        Municipality
                    </label>

                    <input
                        id="municipality"
                        value={municipality}
                        onChange={(event) => {
                            setMunicipality(event.target.value);
                            setError("");
                        }}
                        placeholder="e.g. Pavia, Torino"
                        required
                        maxLength={100}
                        className="w-full md:w-72
                                   border border-pratica-border
                                   rounded-lg px-4 py-3
                                   outline-none
                                   focus:ring-2
                                   focus:ring-pratica-accent/30"
                    />
                </div>

                <div className="flex justify-end mt-6">
                    <button
                        type="submit"
                        disabled={
                            loading ||
                            situation.trim().length < 10 ||
                            !municipality.trim()
                        }
                        className="flex items-center gap-2
                                   bg-pratica-primary
                                   text-white rounded-lg
                                   px-5 py-3 font-medium
                                   hover:bg-pratica-accent
                                   disabled:opacity-40
                                   transition-colors"
                    >
                        {loading ? "Creating procedure..." : "Get started"}
                        <ArrowRight size={18} />
                    </button>
                </div>

                {error && (
                    <p
                        role="alert"
                        className="mt-4 text-sm text-red-600"
                    >
                        {error}
                    </p>
                )}
            </form>

            <section className="mt-12">
                <h2 className="text-xl font-semibold mb-5">
                    Common procedures
                </h2>

                <div className="grid grid-cols-1
                                sm:grid-cols-2 gap-4">

                    {procedures.map(
                        ({
                             title,
                             description,
                             icon: Icon,
                             prompt,
                         }) => (
                            <button
                                key={title}
                                type="button"
                                onClick={() => {
                                    setSituation(prompt);
                                    setError("");
                                    document
                                        .getElementById("situation")
                                        ?.focus();
                                }}
                                className="bg-white rounded-xl
                                           border border-pratica-border
                                           text-left p-5
                                           hover:border-pratica-accent
                                           hover:shadow-sm
                                           transition-all"
                            >
                                <Icon
                                    size={25}
                                    className="text-pratica-accent mb-4"
                                />

                                <h3 className="font-semibold">
                                    {title}
                                </h3>

                                <p className="mt-1 text-sm
                                              text-pratica-muted">
                                    {description}
                                </p>
                            </button>
                        )
                    )}

                </div>
            </section>

            <footer className="mt-10 flex items-center gap-2
                               text-sm text-pratica-muted">
                <ShieldCheck size={18} />
                Official sources. Transparent guidance.
                Human control.
            </footer>

        </main>
    );
}