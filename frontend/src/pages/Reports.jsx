
import { useEffect, useState } from "react";
import { ArrowUpRight, FileText, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { getReports, deleteReport } from "../services/api";
import { useAuth } from "../context/authContext";
import { useResearch } from "../context/researchContext";

import AuthGate from "../components/auth/AuthGate";
import GlassCard from "../components/ui/GlassCard";


function Reports() {

    const { status, user } = useAuth();

    if (status !== "authenticated" || !user) {
        return <AuthGate />;
    }

    return <ReportsContent key={user.id} />;

}


function ReportsContent() {

    const navigate = useNavigate();

    const { clearReportReference } = useResearch();

    const [reports, setReports] = useState([]);
    const [loading, setLoading] = useState(true);
    const [deletingId, setDeletingId] = useState(null);
    const [loadError, setLoadError] = useState(false);
    const [reloadKey, setReloadKey] = useState(0);


    // Load saved reports

    useEffect(() => {

        let active = true;

        const loadReports = async () => {

            try {

                const response = await getReports();

                if (active) {
                    setReports(response.data);
                    setLoadError(false);
                }

            } catch {

                if (active) {
                    setLoadError(true);
                }

            } finally {

                if (active) {
                    setLoading(false);
                }

            }

        };

        loadReports();

        return () => {
            active = false;
        };

    }, [reloadKey]);


    // Delete a saved report

    const handleDelete = async (report) => {

        if (deletingId) return;

        const confirmed = window.confirm(
            `Permanently delete the ${report.ticker} research report?`
        );

        if (!confirmed) return;

        setDeletingId(report.id);

        try {

            await deleteReport(report.id);

            clearReportReference(report.id);

            setReports((previous) =>
                previous.filter((item) => item.id !== report.id)
            );

            toast.success("Report deleted");

        } catch {

            toast.error(
                "Unable to delete report. Please try again."
            );

        } finally {

            setDeletingId(null);

        }

    };


    return (

        <main className="min-h-screen px-8 py-10">

            <div className="mx-auto max-w-6xl">

                {/* Page Header */}

                <div className="mb-10">

                    <p className="section-label">
                        ARCHIVE
                    </p>

                    <h1 className="page-title mt-2">
                        Research Reports
                    </h1>

                    <p className="page-subtitle mt-2 max-w-2xl">
                        A record of your completed investment research.
                    </p>

                </div>


                {loading ? (

                    <div className="flex items-center gap-3 text-[var(--text-muted)]">

                        <div className="
                            h-4
                            w-4
                            animate-spin
                            rounded-full
                            border-2
                            border-[var(--border)]
                            border-t-[var(--judgment)]
                        " />

                        Loading reports...

                    </div>

                ) : loadError ? (

                    <GlassCard>

                        <div className="py-12 text-center">

                            <h2 className="section-title">
                                Unable to load reports
                            </h2>

                            <p className="section-description mt-2">
                                Something went wrong while retrieving your reports.
                            </p>

                            <button
                                onClick={() => {
                                    setLoading(true);
                                    setLoadError(false);
                                    setReloadKey((value) => value + 1);
                                }}
                                className="
                                    mt-4
                                    text-sm
                                    text-[var(--judgment)]
                                    hover:underline
                                "
                            >
                                Retry
                            </button>

                        </div>

                    </GlassCard>

                ) : reports.length === 0 ? (

                    <GlassCard>

                        <div className="py-12 text-center">

                            <FileText
                                size={32}
                                className="mx-auto mb-4 text-[var(--text-muted)]"
                            />

                            <h2 className="section-title">
                                No research reports yet
                            </h2>

                            <p className="section-description mt-2">
                                Completed research will appear here.
                            </p>

                        </div>

                    </GlassCard>

                ) : (

                    <div className="space-y-4">

                        {reports.map((report) => (

                            <GlassCard
                                key={report.id}
                                className="
                                    group
                                    transition-all
                                    duration-200
                                    hover:-translate-y-0.5
                                "
                            >

                                <div className="
                                    flex
                                    flex-col
                                    gap-6
                                    md:flex-row
                                    md:items-center
                                    md:justify-between
                                ">

                                    {/* Report Information */}

                                    <div className="min-w-0">

                                        <div className="flex items-center gap-3">

                                            <span className="
                                                text-lg
                                                font-semibold
                                                tracking-tight
                                                text-[var(--text-primary)]
                                            ">
                                                {report.ticker}
                                            </span>

                                            {report.risk_level && (

                                                <span className="
                                                    rounded-full
                                                    border
                                                    border-[var(--border)]
                                                    px-2.5
                                                    py-1
                                                    text-xs
                                                    text-[var(--text-secondary)]
                                                ">
                                                    Risk: {report.risk_level}
                                                </span>

                                            )}

                                        </div>

                                        <h2 className="
                                            mt-2
                                            font-medium
                                            text-[var(--text-primary)]
                                        ">
                                            {report.company}
                                        </h2>

                                        <p className="
                                            mt-1
                                            truncate
                                            text-sm
                                            text-[var(--text-muted)]
                                        ">
                                            {report.query}
                                        </p>

                                    </div>


                                    {/* Report Metadata and Actions */}

                                    <div className="
                                        flex
                                        shrink-0
                                        flex-wrap
                                        items-center
                                        gap-6
                                    ">

                                        <div className="text-right">

                                            <p className="
                                                text-xs
                                                uppercase
                                                tracking-wider
                                                text-[var(--text-muted)]
                                            ">
                                                Quality
                                            </p>

                                            <p className="
                                                mt-1
                                                text-sm
                                                font-medium
                                                text-[var(--text-primary)]
                                            ">
                                                {report.quality ?? "—"}
                                            </p>

                                        </div>


                                        <div className="text-right">

                                            <p className="
                                                text-xs
                                                uppercase
                                                tracking-wider
                                                text-[var(--text-muted)]
                                            ">
                                                Date
                                            </p>

                                            <p className="
                                                mt-1
                                                text-sm
                                                text-[var(--text-secondary)]
                                            ">
                                                {new Date(
                                                    report.created_at
                                                ).toLocaleDateString(
                                                    "en-US",
                                                    {
                                                        month: "short",
                                                        day: "numeric",
                                                        year: "numeric",
                                                    }
                                                )}
                                            </p>

                                        </div>


                                        {/* Open Report */}

                                        <button
                                            type="button"
                                            onClick={() =>
                                                navigate(`/reports/${report.id}`)
                                            }
                                            disabled={deletingId === report.id}
                                            className="
                                                flex
                                                items-center
                                                gap-2
                                                text-sm
                                                font-medium
                                                text-[var(--text-primary)]
                                                transition-colors
                                                hover:text-[var(--judgment)]
                                                disabled:opacity-40
                                            "
                                        >
                                            Open

                                            <ArrowUpRight size={16} />

                                        </button>


                                        {/* Delete Report */}

                                        <button
                                            type="button"
                                            onClick={() => handleDelete(report)}
                                            disabled={deletingId !== null}
                                            title="Delete report"
                                            aria-label={`Delete ${report.ticker} report`}
                                            className="
                                                rounded-lg
                                                p-2
                                                text-[var(--text-muted)]
                                                transition-colors
                                                hover:bg-red-500/10
                                                hover:text-red-400
                                                disabled:cursor-not-allowed
                                                disabled:opacity-40
                                            "
                                        >

                                            {deletingId === report.id ? (

                                                <div className="
                                                    h-4
                                                    w-4
                                                    animate-spin
                                                    rounded-full
                                                    border-2
                                                    border-[var(--border)]
                                                    border-t-[var(--judgment)]
                                                " />

                                            ) : (

                                                <Trash2 size={17} />

                                            )}

                                        </button>

                                    </div>

                                </div>

                            </GlassCard>

                        ))}

                    </div>

                )}

            </div>

        </main>

    );

}

export default Reports;