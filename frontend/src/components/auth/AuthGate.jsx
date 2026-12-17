
import { LockKeyhole, LoaderCircle } from "lucide-react";
import { useAuth } from "../../context/authContext";
import GlassCard from "../ui/GlassCard";

export default function AuthGate() {
    const { status, refreshSession } = useAuth();

    return (
        <main className="min-h-screen px-8 py-10">
            <div className="mx-auto max-w-5xl">
                <GlassCard>
                    <div className="py-12 text-center">
                        {status === "loading" ? (
                            <>
                                <LoaderCircle
                                    size={32}
                                    className="mx-auto mb-4 animate-spin text-[var(--text-muted)]"
                                />
                                <h2 className="section-title">
                                    Checking session...
                                </h2>
                            </>
                        ) : status === "error" ? (
                            <>
                                <h2 className="section-title">
                                    Unable to verify session
                                </h2>
                                <button
                                    onClick={refreshSession}
                                    className="mt-4 text-sm text-[var(--judgment)]"
                                >
                                    Retry connection
                                </button>
                            </>
                        ) : (
                            <>
                                <LockKeyhole
                                    size={32}
                                    className="mx-auto mb-4 text-[var(--judgment)]"
                                />

                                <h2 className="section-title">
                                    Your research, in one place.
                                </h2>

                                <p className="section-description mt-2">
                                    Sign in with Google using the sidebar
                                    to access your saved reports.
                                </p>
                            </>
                        )}
                    </div>
                </GlassCard>
            </div>
        </main>
    );
}