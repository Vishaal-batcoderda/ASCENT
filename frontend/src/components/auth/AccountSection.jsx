import { LogOut, UserRound, LoaderCircle } from "lucide-react";

import { useAuth } from "../../context/authContext";
import GoogleSignIn from "./GoogleSignIn";

export default function AccountSection({ collapsed }) {
    const {
        user,
        status,
        busy,
        logout,
        refreshSession,
    } = useAuth();

    return (
        <div className="-mx-4 mb-3 border-b border-[var(--border)] px-4 pb-3">
            {status === "loading" && (
                <div
                    className={`flex h-10 items-center gap-3 px-3 ${
                        collapsed ? "justify-center" : ""
                    }`}
                >
                    <LoaderCircle
                        size={18}
                        className="shrink-0 animate-spin text-[var(--text-muted)]"
                    />

                    <span
                        className={`overflow-hidden whitespace-nowrap text-xs text-[var(--text-muted)] transition-all duration-200 ease-out ${
                            collapsed
                                ? "w-0 translate-x-[-8px] opacity-0"
                                : "w-auto translate-x-0 opacity-100"
                        }`}
                    >
                        Checking session...
                    </span>
                </div>
            )}

            {status === "error" && (
                <button
                    type="button"
                    onClick={refreshSession}
                    className={`flex h-10 w-full items-center rounded-lg px-3 text-xs text-[var(--text-secondary)] transition-colors hover:bg-[var(--card)] hover:text-[var(--text-primary)] ${
                        collapsed ? "justify-center" : ""
                    }`}
                >
                    <span className="whitespace-nowrap">
                        {collapsed ? "Retry" : "Retry connection"}
                    </span>
                </button>
            )}

            {status === "guest" && (
                <div className="flex flex-col">
                    <div
                        className={`overflow-hidden transition-all duration-200 ease-out ${
                            collapsed
                                ? "mb-0 max-h-0 opacity-0"
                                : "mb-3 max-h-20 opacity-100"
                        }`}
                        aria-hidden={collapsed}
                    >
                        <p className="whitespace-nowrap text-sm font-medium text-[var(--text-primary)]">
                            Guest session
                        </p>

                        <p className="mt-1 text-xs leading-relaxed text-[var(--text-muted)]">
                            Sign in to automatically save research and export
                            PDFs.
                        </p>
                    </div>

                    <GoogleSignIn collapsed={collapsed} />
                </div>
            )}

            {status === "authenticated" && user && (
                <div className="flex flex-col gap-1.5">
                    <div
                        className={`flex items-center gap-3 px-1.5 ${
                            collapsed ? "justify-center" : ""
                        }`}
                        title={collapsed ? user.name || user.email : undefined}
                    >
                        {user.picture ? (
                            <img
                                src={user.picture}
                                alt="Profile"
                                referrerPolicy="no-referrer"
                                className="h-9 w-9 shrink-0 rounded-full object-cover"
                            />
                        ) : (
                            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[var(--card)] text-[var(--text-secondary)]">
                                <UserRound size={18} />
                            </div>
                        )}

                        <div
                            className={`min-w-0 overflow-hidden transition-all duration-200 ease-out ${
                                collapsed
                                    ? "w-0 translate-x-[-8px] opacity-0"
                                    : "w-auto translate-x-0 opacity-100"
                            }`}
                        >
                            <p className="truncate text-sm font-medium text-[var(--text-primary)]">
                                {user.name || "ASCENT user"}
                            </p>

                            <p className="truncate text-xs text-[var(--text-muted)]">
                                {user.email}
                            </p>
                        </div>
                    </div>

                    <button
                        type="button"
                        onClick={logout}
                        disabled={busy}
                        title="Sign out"
                        aria-label="Sign out"
                        className={`flex h-10 w-full items-center gap-3 rounded-lg px-3 text-sm text-[var(--text-muted)] transition-colors duration-150 hover:bg-[var(--card)] hover:text-[var(--text-primary)] disabled:opacity-50 ${
                            collapsed ? "justify-center" : ""
                        }`}
                    >
                        <LogOut size={18} className="shrink-0" />

                        <span
                            className={`overflow-hidden whitespace-nowrap transition-all duration-200 ease-out ${
                                collapsed
                                    ? "w-0 translate-x-[-8px] opacity-0"
                                    : "w-auto translate-x-0 opacity-100"
                            }`}
                        >
                            {busy ? "Signing out..." : "Sign out"}
                        </span>
                    </button>
                </div>
            )}
        </div>
    );
}