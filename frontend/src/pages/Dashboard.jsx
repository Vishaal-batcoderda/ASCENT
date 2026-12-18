import { useEffect, useRef } from "react";
import {
    Search,
    Loader2,
    PlusCircle,
    ArrowRight,
    CheckCircle2,
    AlertCircle,
    CloudOff,
} from "lucide-react";
import { useAuth } from "../context/authContext";
import { useResearch } from "../context/researchContext";
import Timeline from "../components/ui/Timeline";
import GlowBackground from "../components/ui/GlowBackground";
import GlassCard from "../components/ui/GlassCard";
import PriceChartCard from "../components/cards/PriceChartCard";
import MarketCard from "../components/cards/MarketCard";
import TechnicalCard from "../components/cards/TechnicalCard";
import NewsCard from "../components/cards/NewsCard";
import AnalysisCard from "../components/cards/AnalysisCard";
import RiskCard from "../components/cards/RiskCard";
import ReflectionCard from "../components/cards/ReflectionCard";
import ReportCard from "../components/cards/ReportCard";
import { hasPartialReportContent } from "../utils/reportContent";

function Dashboard() {
    const {
        ticker,
        setTicker,
        query,
        setQuery,
        loading,
        timelineProgress,
        executionPlan,
        analysisComplete,
        market,
        technical,
        history,
        news,
        analysis,
        risk,
        reflection,
        report,
        reportId,
        saveStatus,
        canSaveReport,
        retrySave,
        startResearch,
        clearResearch,
    } = useResearch();

    const { status } = useAuth();
    const resultsRef = useRef(null);
    const firstResultRef = useRef(null);
    const partialReport = {
        ticker,
        company: market?.company,
        query,
        market,
        technical,
        history,
        news,
        analysis,
        risk,
        reflection,
    };
    const showSavedPartialReport = saveStatus === "saved"
        && !(typeof report === "string" && report.trim())
        && hasPartialReportContent(partialReport);

    useEffect(() => {
        if (executionPlan.length > 0) {
            requestAnimationFrame(() => {
                resultsRef.current?.scrollIntoView({
                    behavior: "smooth",
                    block: "start",
                });
            });
        }
    }, [executionPlan]);

    useEffect(() => {
        if (analysisComplete) {
            requestAnimationFrame(() => {
                firstResultRef.current?.scrollIntoView({
                    behavior: "smooth",
                    block: "start",
                });
            });
        }
    }, [analysisComplete]);

    const resetResearch = () => {
        clearResearch();
        window.scrollTo({
            top: 0,
            behavior: "smooth",
        });
    };

    const analyzeStock = () => startResearch();

    return (
        <>
            <GlowBackground />

            <main
                className={`
                    min-h-screen
                    bg-[var(--bg)]
                    transition-all
                    duration-500
                    ${!analysisComplete
                        ? "flex items-center justify-center"
                        : ""
                    }
                `}
            >

                <div
                    className={`
                        mx-auto
                        max-w-7xl
                        w-full
                        px-8
                        transition-all
                        duration-500
                        ${!analysisComplete
                            ? "max-w-5xl"
                            : "max-w-5xl py-8"
                        }
                    `}
                >

                    {/* Landing Section */}
                    <div
                        className={`
                            transition-all
                            duration-500
                            ${!analysisComplete
                                ? "text-center mb-12"
                                : "mb-10"
                            }
                        `}
                    >

                        <h1 className="page-title">
                            ASCENT
                        </h1>

                        <p
                            className={`
                                page-subtitle
                                ${!analysisComplete
                                    ? "mx-auto max-w-xl"
                                    : ""
                                }
                            `}
                        >
                            Professional investment research powered by transparent AI reasoning.
                        </p>

                    </div>

                    {/* Search */}
                    <GlassCard
                        className={`
                            max-w-3xl
                            mx-auto
                            ${analysisComplete ? "mb-10" : ""}
                        `}
                    >

                        <div className="max-w-4xl">

                            <h2 className="section-title">
                                Research a Company
                            </h2>

                            <p className="section-description mt-3 max-w-3xl">
                                Research any public company using transparent
                                multi-agent AI reasoning.
                            </p>

                        </div>

                        <div className="mt-8 space-y-4">

                            <input
                                type="text"
                                value={ticker}
                                disabled={loading}
                                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                                placeholder="Ticker (AAPL)"
                                className="w-full ascent-input"
                            />

                            <input
                                type="text"
                                value={query}
                                disabled={loading}
                                onChange={(e) => setQuery(e.target.value)}
                                placeholder="Describe what you'd like ASCENT to investigate..."
                                className="w-full ascent-input"
                            />

                            <button
                                onClick={analyzeStock}
                                disabled={loading}
                                className="
                                    flex items-center justify-center gap-2
                                    rounded-xl
                                    ml-auto px-4 py-3
                                    bg-[#DEBD7D]
                                    hover:bg-[#E8C98E]
                                    text-[#ffffff]
                                    border border-[#F2D7A1]/40
                                    shadow-[0_8px_32px_rgba(222,189,125,0.40)]
                                    hover:shadow-[0_10px_36px_rgba(222,189,125,0.55)]
                                    hover:-translate-y-0.5
                                    transition-all duration-300
                                    disabled:opacity-60 disabled:cursor-not-allowed
                                "
                            >
                                {loading ? (
                                    <>
                                        <div className="w-4 h-4 border-2 border-black border-t-transparent rounded-full animate-spin" />
                                        Analyzing...
                                    </>
                                ) : (
                                    <>
                                        <Search size={18} />
                                        Analyze
                                    </>
                                )}
                            </button>

                        </div>

                    </GlassCard>
                    {(loading || analysisComplete) && (

                        <div
                            ref={resultsRef}
                            className="mt-10 space-y-8 scroll-mt-8"
                        >

                            {loading && executionPlan.length === 0 && (
                                <div
                                    className="
                                        mb-10 flex items-center gap-3
                                        rounded-2xl border border-(--border)
                                        bg-(--surface) p-6
                                        ascent-results-reveal
                                    "
                                    role="status"
                                >
                                    <Loader2
                                        size={22}
                                        className="animate-spin text-(--accent)"
                                    />

                                    <span className="text-(--text-muted)">
                                        Selecting research agents...
                                    </span>
                                </div>
                            )}

                            {executionPlan.length > 0 && (
                                <div className="ascent-results-reveal">
                                    <Timeline
                                        agents={executionPlan}
                                        completed={timelineProgress}
                                        finished={analysisComplete}
                                    />
                                </div>
                            )}
                            {analysisComplete && (
                                <div
                                    ref={firstResultRef}
                                    className="ascent-results-reveal scroll-mt-8"
                                >

                                    <div
                                        role="status"
                                        className="mb-6 flex flex-wrap items-center justify-end gap-2 text-xs text-[var(--text-muted)]"
                                    >

                                        {status === "guest" && saveStatus !== "deleted" && (
                                            <>
                                                <CloudOff size={15} />
                                                Sign in to automatically save this research.
                                            </>
                                        )}

                                        {status === "authenticated" && saveStatus === "saving" && (
                                            <>
                                                <Loader2 size={15} className="animate-spin" />
                                                Saving research...
                                            </>
                                        )}

                                        {status === "authenticated" && saveStatus === "saved" && (
                                            <>
                                                <CheckCircle2
                                                    size={15}
                                                    className="text-emerald-400"
                                                />
                                                Saved to your reports
                                            </>
                                        )}

                                        {status === "authenticated" && saveStatus === "failed" && (
                                            <>
                                                <AlertCircle
                                                    size={15}
                                                    className="text-amber-400"
                                                />

                                                Research completed, but saving failed.

                                                {canSaveReport && (
                                                    <button
                                                        type="button"
                                                        onClick={retrySave}
                                                        className="text-[var(--judgment)] hover:underline"
                                                    >
                                                        Retry
                                                    </button>
                                                )}
                                            </>
                                        )}

                                        {saveStatus === "deleted" && (
                                            <>
                                                <CloudOff size={15} />
                                                Report removed from your archive.
                                            </>
                                        )}

                                    </div>

                                    {(market || technical) && (
                                        <div className={`grid gap-6 mb-6 ${market && technical ? "grid-cols-1 lg:grid-cols-2" : "grid-cols-1"}`}>
                                            {market && <MarketCard market={market} />}
                                            {technical && (
                                                <TechnicalCard
                                                    technical={technical}
                                                    currency={market?.currency}
                                                />
                                            )}
                                        </div>
                                    )}

                                    <div className="space-y-6">
                                        {history?.length > 0 && (
                                            <PriceChartCard
                                                history={history}
                                                currency={market?.currency}
                                            />
                                        )}

                                        {news && <NewsCard news={news} />}

                                        {analysis && <AnalysisCard analysis={analysis} />}

                                        {risk && <RiskCard risk={risk} />}

                                        {reflection && <ReflectionCard reflection={reflection} />}

                                        {(report || showSavedPartialReport) && (
                                            <ReportCard
                                                report={report}
                                                reportId={saveStatus === "saved" ? reportId : null}
                                                partialReport={partialReport}
                                            />
                                        )}
                                    </div>
                                    <div className="mt-12 flex justify-center ascent-results-reveal">
                                        <button
                                            onClick={resetResearch}
                                            className="
                                                group
                                                flex items-center gap-2
                                                rounded-xl
                                                px-6 py-3
                                                font-medium
                                                bg-[#DEBD7D]
                                                hover:bg-[#E8C98E]
                                                text-[#ffffff]
                                                border border-[#F2D7A1]/40
                                                shadow-[0_8px_32px_rgba(222,189,125,0.40)]
                                                hover:shadow-[0_10px_36px_rgba(222,189,125,0.55)]
                                                hover:-translate-y-0.5
                                                transition-all duration-300
                                            "
                                        >
                                            <PlusCircle size={18} />
                                            Research Another Stock
                                            <ArrowRight size={16} />
                                        </button>
                                    </div>

                                </div>
                            )}

                        </div>

                    )}

                </div>

            </main>

        </>
    );
}

export default Dashboard;