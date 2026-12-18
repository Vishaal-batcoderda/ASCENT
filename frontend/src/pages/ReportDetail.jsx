import { useEffect, useState } from "react";
import { ArrowLeft, Copy, Download } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { getReport, getReportPdf } from "../services/api";
import { useAuth } from "../context/authContext";
import AuthGate from "../components/auth/AuthGate";
import { toast } from "sonner";
import GlassCard from "../components/ui/GlassCard";
import MarkdownContent from "../components/ui/MarkdownContent";
import MarketCard from "../components/cards/MarketCard";
import TechnicalCard from "../components/cards/TechnicalCard";
import PriceChartCard from "../components/cards/PriceChartCard";
import NewsCard from "../components/cards/NewsCard";
import AnalysisCard from "../components/cards/AnalysisCard";
import RiskCard from "../components/cards/RiskCard";
import ReflectionCard from "../components/cards/ReflectionCard";
import {
    buildReportCopyText,
    hasMarketContent,
    hasTechnicalContent,
    hasRiskContent,
    hasReflectionContent,
    validHistory,
} from "../utils/reportContent";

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

    const hasFinalReport = typeof report?.report === "string" && report.report.trim().length > 0;
    const copyText = buildReportCopyText(report);
    const hasMeaningfulContent = Boolean(copyText);
    const market = report?.market && typeof report.market === "object"
        ? report.market
        : null;
    const technical = report?.technical && typeof report.technical === "object"
        ? report.technical
        : null;
    const history = validHistory(report?.history);
    const hasMarket = hasMarketContent(market);
    const hasTechnical = hasTechnicalContent(technical);
    const ticker = typeof report?.ticker === "string" && report.ticker.trim()
        ? report.ticker.trim()
        : (typeof market?.ticker === "string" && market.ticker.trim()
            ? market.ticker.trim()
            : "Research");
    const company = typeof report?.company === "string" && report.company.trim()
        ? report.company.trim()
        : (typeof market?.company === "string" && market.company.trim()
            ? market.company.trim()
            : null);
    const query = typeof report?.query === "string" && report.query.trim()
        ? report.query.trim()
        : null;
    const createdAt = report?.created_at ? new Date(report.created_at) : null;
    const hasValidCreatedAt = createdAt && Number.isFinite(createdAt.getTime());

    const copyReport = async () => {

        if (!copyText) return;

        try {
            await navigator.clipboard.writeText(copyText);
            toast.success("Research copied to clipboard.");
        } catch {
            toast.error("Unable to copy research. Please try again.");
        }

    };


    const exportPDF = async () => {

        if (!report?.id || !hasMeaningfulContent || exporting) return;

        setExporting(true);

        try {

            const response = await getReportPdf(report.id);

            const url = window.URL.createObjectURL(response.data);

            const link = document.createElement("a");

            link.href = url;

            link.download = `ASCENT_${ticker}_Investment_Report.pdf`;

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

    const reportActions = (
        <div className="flex items-center gap-2">
            {copyText && (
                <button
                    onClick={copyReport}
                    className="
                        flex items-center gap-2 rounded-lg border border-[var(--border)]
                        px-3 py-2 text-sm text-[var(--text-secondary)] transition-colors
                        hover:bg-[var(--card)] hover:text-[var(--text-primary)]
                    "
                >
                    <Copy size={15} />
                    Copy
                </button>
            )}
            {report?.id && hasMeaningfulContent && (
                <button
                    onClick={exportPDF}
                    disabled={exporting}
                    className="
                        flex items-center gap-2 rounded-lg border border-[var(--border)]
                        px-3 py-2 text-sm text-[var(--text-secondary)] transition-colors
                        hover:bg-[var(--card)] hover:text-[var(--text-primary)]
                        disabled:cursor-not-allowed disabled:opacity-50
                    "
                >
                    <Download size={15} />
                    {exporting ? "Exporting..." : "Export PDF"}
                </button>
            )}
        </div>
    );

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
                                {ticker}
                            </h1>

                            {company && (
                                <p className="
                                    mt-2
                                    text-lg
                                    text-[var(--text-secondary)]
                                ">
                                    {company}
                                </p>
                            )}

                        </div>

                        <div className="
                            flex
                            items-center
                            gap-3
                        ">

                            {typeof report.risk_level === "string"
                                && report.risk_level.trim()
                                && report.risk_level !== "Unknown" && (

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

                            {typeof report.quality === "string"
                                && report.quality.trim()
                                && report.quality !== "Unknown" && (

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

                    {hasValidCreatedAt && (
                        <p className="
                            mt-4
                            text-sm
                            text-[var(--text-muted)]
                        ">
                        {createdAt.toLocaleDateString(
                            "en-US",
                            {
                                month: "long",
                                day: "numeric",
                                year: "numeric",
                            }
                        )}
                        </p>
                    )}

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
                        {query || "No research question was recorded."}
                    </p>

                </GlassCard>


                {hasFinalReport ? (
                    <GlassCard>
                        <div className="
                            mb-8
                            flex
                            items-center
                            justify-between
                            gap-4
                        ">
                            <div>
                                <p className="section-label">VERDICT</p>
                                <h2 className="card-title mt-2">
                                    Investment Report
                                </h2>
                            </div>
                            {reportActions}
                        </div>
                        <MarkdownContent>
                            {report.report}
                        </MarkdownContent>
                    </GlassCard>
                ) : (
                    <>
                        {hasMeaningfulContent && (
                            <div className="mb-6 flex justify-end">
                                {reportActions}
                            </div>
                        )}

                        {hasMeaningfulContent ? (
                            <div className="space-y-6">
                                {(hasMarket || hasTechnical) && (
                                    <div className={`grid gap-6 ${hasMarket && hasTechnical ? "grid-cols-1 lg:grid-cols-2" : "grid-cols-1"}`}>
                                        {hasMarket && <MarketCard market={market} />}
                                        {hasTechnical && (
                                            <TechnicalCard
                                                technical={technical}
                                                currency={market?.currency}
                                            />
                                        )}
                                    </div>
                                )}
                                {history.length > 0 && (
                                    <PriceChartCard
                                        history={history}
                                        currency={market?.currency}
                                    />
                                )}
                                {typeof report.news === "string" && report.news.trim() && (
                                    <NewsCard news={report.news} />
                                )}
                                {typeof report.analysis === "string" && report.analysis.trim() && (
                                    <AnalysisCard analysis={report.analysis} />
                                )}
                                {hasRiskContent(report.risk) && <RiskCard risk={report.risk} />}
                                {hasReflectionContent(report.reflection) && (
                                    <ReflectionCard reflection={report.reflection} />
                                )}
                            </div>
                        ) : (
                            <GlassCard>
                                <p className="card-description">
                                    No research details were saved with this report.
                                </p>
                            </GlassCard>
                        )}
                    </>
                )}

            </div>

        </main>
    );
}

export default ReportDetail;