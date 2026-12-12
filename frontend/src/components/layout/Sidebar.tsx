import {
    House,
    FolderOpen,
    Plus,
    ShieldCheck,
} from "lucide-react";

import { NavLink } from "react-router-dom";

const navigation = [
    {
        label: "Overview",
        path: "/",
        icon: House,
    },
    {
        label: "My procedures",
        path: "/cases",
        icon: FolderOpen,
    },
];

export default function Sidebar() {
    return (
        <aside
            className="
                hidden md:flex
                w-64 shrink-0
                flex-col
                bg-white
                border-r border-pratica-border
                min-h-screen
                p-5
            "
        >
            <NavLink
                to="/"
                className="text-3xl font-bold tracking-tight
                           text-pratica-primary mb-10"
            >
                pratica.
            </NavLink>

            <NavLink
                to="/?new=1"
                className="
                    flex items-center justify-center gap-2
                    bg-pratica-primary text-white
                    rounded-lg px-4 py-3
                    font-medium
                    hover:bg-pratica-accent
                    transition-colors
                "
            >
                <Plus size={19} />
                New procedure
            </NavLink>

            <p className="mt-10 mb-3 text-xs font-semibold
                          tracking-wider text-pratica-muted">
                WORKSPACE
            </p>

            <nav className="flex flex-col gap-1">
                {navigation.map(
                    ({ label, path, icon: Icon }) => (
                        <NavLink
                            key={path}
                            to={path}
                            end={path === "/"}
                            className={({ isActive }) =>
                                `flex items-center gap-3
                                 rounded-lg px-3 py-3
                                 text-sm transition-colors
                                 ${
                                    isActive
                                        ? "bg-pratica-primary/10 text-pratica-primary font-medium"
                                        : "text-pratica-muted hover:bg-pratica-background"
                                }`
                            }
                        >
                            <Icon size={19} />
                            {label}
                        </NavLink>
                    )
                )}
            </nav>

            <div className="mt-auto pt-6
                            border-t border-pratica-border">
                <div className="flex items-center gap-2
                                text-xs text-pratica-muted">
                    <ShieldCheck size={17} />
                    Human-centered AI
                </div>
            </div>
        </aside>
    );
}