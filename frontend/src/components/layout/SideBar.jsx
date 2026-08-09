import {
    Search,
    FileText,
    Network,
    Info,
    PanelLeftClose,
    PanelLeftOpen,
} from "lucide-react";

import { NavLink } from "react-router-dom";
import { motion } from "framer-motion";

const NAV_ITEMS = [
    {
        label: "Research",
        path: "/research",
        icon: Search,
    },
    {
        label: "Reports",
        path: "/reports",
        icon: FileText,
    },
    {
        label: "Methodology",
        path: "/methodology",
        icon: Network,
    },
    {
        label: "About",
        path: "/about",
        icon: Info,
    },
];

function Sidebar({ collapsed, setCollapsed }) {

    return (
        <aside
            className={`
                fixed
                left-0
                top-0
                z-50
                h-screen
                overflow-hidden
                border-r
                border-[var(--border)]
                bg-[var(--surface)]
                transition-[width]
                duration-300
                ease-in-out
                ${collapsed ? "w-20" : "w-64"}
            `}
        >

            {/* Brand */}

            <div
                className="
                    flex
                    h-20
                    items-center
                    border-b
                    border-[var(--border)]
                    px-6
                "
            >

                <div className="flex min-w-max items-center gap-3">

                    {/* Logo */}

                    <div
                        className="
                            flex
                            h-8
                            w-8
                            shrink-0
                            items-center
                            justify-center
                            rounded-lg
                            border
                            border-[var(--border)]
                            bg-[var(--card)]
                            text-sm
                            font-semibold
                            text-[var(--text-primary)]
                        "
                    >
                        A
                    </div>

                    {/* Brand name */}

                    <span
                        className={`
                            overflow-hidden
                            whitespace-nowrap
                            text-lg
                            font-semibold
                            tracking-tight
                            text-[var(--text-primary)]
                            transition-all
                            duration-200
                            ease-out
                            ${
                                collapsed
                                    ? "w-0 translate-x-[-8px] opacity-0"
                                    : "w-[76px] translate-x-0 opacity-100"
                            }
                        `}
                    >
                        ASCENT
                    </span>

                </div>

            </div>


            {/* Navigation */}

            <nav className="flex flex-col gap-1.5 p-4">

                {NAV_ITEMS.map((item) => {

                    const Icon = item.icon;

                    return (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            title={collapsed ? item.label : undefined}
                            className="
                                relative
                                flex
                                h-11
                                items-center
                                gap-3
                                rounded-lg
                                px-3
                                text-sm
                                text-[var(--text-secondary)]
                                transition-colors
                                duration-150
                                hover:bg-[var(--card)]
                                hover:text-[var(--text-primary)]
                            "
                        >

                            {({ isActive }) => (
                                <>

                                    {/* Active indicator */}

                                    {isActive && (
                                        <motion.div
                                            layoutId="sidebar-active-indicator"
                                            className="
                                                absolute
                                                left-0
                                                top-1/2
                                                z-20
                                                h-5
                                                w-0.5
                                                -translate-y-1/2
                                                rounded-full
                                                bg-[var(--judgment)]
                                            "
                                            transition={{
                                                type: "spring",
                                                stiffness: 450,
                                                damping: 32,
                                                mass: 0.7,
                                            }}
                                        />
                                    )}

                                    {/* Icon */}

                                    <Icon
                                        size={18}
                                        className={`
                                            relative
                                            z-10
                                            shrink-0
                                            ${
                                                isActive
                                                    ? "text-[var(--text-primary)]"
                                                    : ""
                                            }
                                        `}
                                        strokeWidth={
                                            isActive
                                                ? 2
                                                : 1.7
                                        }
                                    />

                                    {/* Label */}

                                    <span
                                        className={`
                                            relative
                                            z-10
                                            whitespace-nowrap
                                            transition-all
                                            duration-200
                                            ease-out
                                            ${
                                                collapsed
                                                    ? "w-0 translate-x-[-8px] opacity-0"
                                                    : "w-auto translate-x-0 opacity-100"
                                            }
                                        `}
                                    >
                                        {item.label}
                                    </span>

                                </>
                            )}

                        </NavLink>
                    );

                })}

            </nav>


            {/* Collapse control */}

            <div
                className="
                    absolute
                    bottom-0
                    left-0
                    right-0
                    border-t
                    border-[var(--border)]
                    p-4
                "
            >

                <button
                    onClick={() => setCollapsed((value) => !value)}
                    className="
                        flex
                        h-10
                        w-max
                        items-center
                        gap-3
                        overflow-hidden
                        rounded-lg
                        px-3
                        text-sm
                        text-[var(--text-muted)]
                        transition-colors
                        duration-150
                        hover:bg-[var(--card)]
                        hover:text-[var(--text-primary)]
                    "
                    aria-label={
                        collapsed
                            ? "Expand sidebar"
                            : "Collapse sidebar"
                    }
                    title={
                        collapsed
                            ? "Expand sidebar"
                            : "Collapse sidebar"
                    }
                >

                    {/* Icon */}

                    {collapsed ? (
                        <PanelLeftOpen
                            size={18}
                            className="shrink-0"
                        />
                    ) : (
                        <PanelLeftClose
                            size={18}
                            className="shrink-0"
                        />
                    )}

                    {/* Label */}

                    <span
                        className={`
                            whitespace-nowrap
                            transition-all
                            duration-200
                            ease-out
                            ${
                                collapsed
                                    ? "w-0 translate-x-[-8px] opacity-0"
                                    : "w-auto translate-x-0 opacity-100"
                            }
                        `}
                    >
                        Collapse sidebar
                    </span>

                </button>

            </div>

        </aside>
    );
}

export default Sidebar;