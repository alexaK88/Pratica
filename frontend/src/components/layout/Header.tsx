import { Globe } from "lucide-react";
import { Link } from "react-router-dom";

export default function Header() {
    return (
        <header
            className="
                flex items-center justify-between
                px-6 py-5
                bg-white
                border-b border-pratica-border
            "
        >
            <Link
                to="/"
                className="md:hidden text-xl font-bold
                           text-pratica-primary"
            >
                pratica.
            </Link>

            <span className="hidden md:block text-sm
                             text-pratica-muted">
                Personal workspace
            </span>

            <div className="flex items-center gap-3">
                <Link
                    to="/cases"
                    className="md:hidden text-sm
                               text-pratica-primary"
                >
                    My procedures
                </Link>

                <span className="flex items-center gap-2
                                 text-sm text-pratica-muted">
                    <Globe size={17} />
                    English
                </span>
            </div>
        </header>
    );
}