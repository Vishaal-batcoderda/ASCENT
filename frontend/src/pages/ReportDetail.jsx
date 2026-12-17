import { useEffect, useState } from "react";
import { ArrowLeft, Copy, Download } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import { getReport, getReportPdf } from "../services/api";
import { useAuth } from "../context/authContext";
import AuthGate from "../components/auth/AuthGate";
import { toast } from "sonner";
import GlassCard from "../components/ui/GlassCard";

function ReportDetail() {

    const { status, user } = useAuth();
    const { id } = useParams();

    if (status !== "authenticated" || !user) {
        return <AuthGate />;
    }

    return <ReportDetailContent key={`${user.id}:${id}`} />;

}

function ReportDetailContent() {

    const { id } = useParams();
    const navigate = useNavigate();

    const [report, setReport] = useState(null);
    const [loading, setLoading] = useState(true);
    const [loadError, setLoadError] = useState(false);
    const [exporting, setExporting] = useState(false);

    useEffect(() => {

        let active = true;

        const loadReport = async () => {

            try {

                const response = await getReport(id);

                if (active) {
                    setReport(response.data);
                }

            } catch (error) {

                if (active) {
                    setReport(null);
                    setLoadError(error.response?.status !== 404);
                }

            } finally {

                if (active) {
                    setLoading(false);
                }

            }

        };

        loadReport();

        return () => {
            active = false;
        };

    }, [id]);

    const copyReport = async () => {

        if (!report?.report) return;

        await navigator.clipboard.writeText(report.report);

    };


    const exportPDF = async () => {

        if (!report?.id || exporting) return;

        setExporting(true);

        try {

            const response = await getReportPdf(report.id);

            const url = window.URL.createObjectURL(response.data);

            const link = document.createElement("a");

            link.href = url;

            link.download =
                `ASCENT_${report.ticker}_Investment_Report.pdf`;

            document.body.appendChild(link);

            link.click();

            link.remove();

            setTimeout(() => {
                window.URL.revokeObjectURL(url);
            }, 1000);

        } catch {

            toast.error("Unable to export PDF. Please try again.");

        } finally {

            setExporting(false);

        }

    };

    if (loading) {

        return (
            <main className="min-h-screen px-8 py-10">

                <div className="mx-auto max-w-5xl">

                    <div className="
                        flex
                        items-center
                        gap-3
                        text-[var(--text-muted)]
                    ">

                        <div className="
                            h-4
                            w-4
                            animate-spin
                            rounded-full
                            border-2
                            border-[var(--border)]
                            border-t-[var(--judgment)]
                        " />

                        Loading report...

                    </div>

                </div>

            </main>
        );

    }

    if (!report) {

        return (
            <main className="min-h-screen px-8 py-10">

                <div className="mx-auto max-w-5xl">

                    <p className="section-label">
                        REPORT
                    </p>

                    <h1 className="page-title mt-2">
                        {loadError ? "Unable to load report" : "Report not found"}
                    </h1>

                    <button
                        onClick={() => navigate("/reports")}
                        className="
                            mt-6
                            flex
                            items-center
                            gap-2
                            text-sm
                            text-[var(--text-secondary)]
                            hover:text-[var(--text-primary)]
                        "
                    >
                        <ArrowLeft size={16} />
                        Back to Reports
                    </button>

                </div>

            </main>
        );

    }

    return (

        <main className="min-h-screen px-8 py-10">

            <div className="mx-auto max-w-5xl">

                {/* Back */}

                <button
                    onClick={() => navigate("/reports")}
                    className="
                        mb-8
                        flex
                        items-center
                        gap-2
                        text-sm
                        text-[var(--text-secondary)]
                        transition-colors
                        hover:text-[var(--text-primary)]
                    "
                >
                    <ArrowLeft size={16} />
                    Reports
                </button>


                {/* Header */}

                <div className="mb-10">

                    <p className="section-label">
                        RESEARCH REPORT
                    </p>

                    <div className="
                        mt-3
                        flex
                        flex-col
                        gap-5
                        md:flex-row
                        md:items-end
                        md:justify-between
                    ">

                        <div>

                            <h1 className="page-title">
                                {report.ticker}
                            </h1>

                            <p className="
                                mt-2
                                text-lg
                                text-[var(--text-secondary)]
                            ">
                                {report.company}
                            </p>

                        </div>

                        <div className="
                            flex
                            items-center
                            gap-3
                        ">

                            {report.risk_level && (

                                <span className="
                                    rounded-full
                                    border
                                    border-[var(--border)]
                                    px-3
                                    py-1.5
                                    text-sm
                                    text-[var(--text-secondary)]
                                ">
                                    Risk: {report.risk_level}
                                </span>

                            )}

                            {report.quality && (

                                <span className="
                                    rounded-full
                                    border
                                    border-[var(--border)]
                                    px-3
                                    py-1.5
                                    text-sm
                                    text-[var(--text-secondary)]
                                ">
                                    Quality: {report.quality}
                                </span>

                            )}

                        </div>

                    </div>

                    <p className="
                        mt-4
                        text-sm
                        text-[var(--text-muted)]
                    ">
                        {new Date(report.created_at).toLocaleDateString(
                            "en-US",
                            {
                                month: "long",
                                day: "numeric",
                                year: "numeric",
                            }
                        )}
                    </p>

                </div>


                {/* Research Context */}

                <GlassCard className="mb-6">

                    <p className="section-label">
                        RESEARCH QUESTION
                    </p>

                    <p className="
                        mt-3
                        leading-7
                        text-[var(--text-primary)]
                    ">
                        {report.query}
                    </p>

                </GlassCard>


                {/* Final Report */}

                <GlassCard>

                    <div className="
                        mb-8
                        flex
                        items-center
                        justify-between
                        gap-4
                    ">

                        <div>

                            <p className="section-label">
                                VERDICT
                            </p>

                            <h2 className="card-title mt-2">
                                Investment Report
                            </h2>

                        </div>

                        <div className="flex items-center gap-2">

                            <button
                                onClick={copyReport}
                                className="
                                    flex
                                    items-center
                                    gap-2
                                    rounded-lg
                                    border
                                    border-[var(--border)]
                                    px-3
                                    py-2
                                    text-sm
                                    text-[var(--text-secondary)]
                                    transition-colors
                                    hover:bg-[var(--card)]
                                    hover:text-[var(--text-primary)]
                                "
                            >
                                <Copy size={15} />
                                Copy
                            </button>

                            <button
                                onClick={exportPDF}
                                disabled={exporting}
                                className="
                                    flex
                                    items-center
                                    gap-2
                                    rounded-lg
                                    border
                                    border-[var(--border)]
                                    px-3
                                    py-2
                                    text-sm
                                    text-[var(--text-secondary)]
                                    transition-colors
                                    hover:bg-[var(--card)]
                                    hover:text-[var(--text-primary)]
                                "
                            >
                                <Download size={15} />
                                {exporting ? "Exporting..." : "Export PDF"}
                            </button>

                        </div>

                    </div>

                    <article
                        className="
                            max-w-none
                            leading-8
                            text-[var(--text-primary)]
                            prose
                            prose-slate
                        "
                    >
                        <ReactMarkdown>
                            {report.report}
                        </ReactMarkdown>
                    </article>

                </GlassCard>

            </div>

        </main>
    );
}

export default ReportDetail;