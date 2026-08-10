import { useEffect, useState } from "react";
import { ArrowUpRight, FileText } from "lucide-react";

import { getReports } from "../services/api";
import GlassCard from "../components/ui/GlassCard";
import { useNavigate } from "react-router-dom";

function Reports() {
    const navigate = useNavigate();
    const [reports, setReports] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {

        const loadReports = async () => {

            try {

                const response = await getReports();

                setReports(response.data);

            } catch (error) {

                console.error("Failed to load reports:", error);

            } finally {

                setLoading(false);

            }

        };

        loadReports();

    }, []);

    return (

        <main className="min-h-screen px-8 py-10">

            <div className="mx-auto max-w-6xl">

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

                                    <div className="
                                        flex
                                        shrink-0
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

                                        <button
                                            onClick={() => navigate(`/reports/${report.id}`)}
                                            className="
                                                flex
                                                items-center
                                                gap-2
                                                text-sm
                                                font-medium
                                                text-[var(--text-primary)]
                                                transition-colors
                                                hover:text-[var(--judgment)]
                                            "
                                        >
                                            Open
                                            <ArrowUpRight size={16} />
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