import { useState } from "react";
import { toast } from "sonner";
import { Search, Loader2 } from "lucide-react";
import { saveReport } from "../services/api";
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

function Dashboard() {
    const [ticker, setTicker] = useState("");
    const [query, setQuery] = useState("");
    const [loading, setLoading] = useState(false);
    const [timelineProgress, setTimelineProgress] = useState(0);
    const [executionPlan, setExecutionPlan] = useState([]);
    const [analysisComplete, setAnalysisComplete] = useState(false);
    const [market, setMarket] = useState(null);

    const [technical, setTechnical] = useState(null);
    const [history, setHistory] = useState([]);
    const [news, setNews] = useState("");
    const [analysis, setAnalysis] = useState("");
    const [risk, setRisk] = useState(null);
    const [reflection, setReflection] = useState(null);
    const [report, setReport] = useState("");
    const [reportId, setReportId] = useState(null);

    const analyzeStock = async () => {

        if (!ticker || !query) return;

        try {

            setLoading(true);
            setTimelineProgress(0);
            setExecutionPlan([]);
            setAnalysisComplete(false);
            setReportId(null);
            setMarket(null);
            setTechnical(null);
            setHistory([]);
            setNews("");
            setAnalysis("");
            setRisk(null);
            setReflection(null);
            setReport("");

            const response = await fetch("http://127.0.0.1:8000/stock/analyze/stream", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    ticker,
                    query,
                }),
            });
            if (!response.ok || !response.body) {
                throw new Error(
                    `Analysis request failed (HTTP ${response.status}).`
                );
            }
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";

            while (true) {

                const { value, done } = await reader.read();

                if (done) break;

                buffer += decoder.decode(value, { stream: true });

                const parts = buffer.split("\n\n");

                buffer = parts.pop();

                const messages = parts.filter(msg => msg.startsWith("data: "));

                for (const message of messages) {

                    const event = JSON.parse(
                        message.replace("data: ", "")
                    );
                    if (event.type === "plan") {
                        setExecutionPlan(event.agents);
                    }
                    else if (event.type === "progress") {
                        setTimelineProgress(event.completed);
                    }
                    else if (event.type === "complete") {
                        setMarket(event.result.market);
                        setTechnical(event.result.technical);
                        setHistory(event.result.history);
                        setNews(event.result.news);
                        setAnalysis(event.result.analysis);
                        setRisk(event.result.risk);
                        setReflection(event.result.reflection);
                        setReport(event.result.report);
                        setAnalysisComplete(true);
                        const savedReport = await saveReport({
                            ticker,
                            company: event.result.market?.company ?? null,
                            query,
                            market: event.result.market,
                            technical: event.result.technical,
                            history: event.result.history,
                            news: event.result.news,
                            analysis: event.result.analysis,
                            risk: event.result.risk,
                            reflection: event.result.reflection,
                            report: event.result.report,
                        });
                        setReportId(savedReport.data.id);
                    }
                    else if (event.type === "error") {
                        throw new Error(
                            event.message || "Analysis failed."
                        );
                    }
                    console.log(event);
                }
            }

        }

        catch (err) {
            console.error("ASCENT analysis error:", err);

            toast.error("Analysis failed", {
                description:
                    err instanceof TypeError
                        ? "Unable to connect to ASCENT."
                        : err.message || "Something went wrong during analysis.",
            });
        }
        finally {
            setLoading(false);
        }
    };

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
                            : "py-8"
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
                            ${!analysisComplete
                                ? "max-w-3xl mx-auto"
                                : "mb-10"
                            }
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
                                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                                placeholder="Ticker (AAPL)"
                                className="w-full ascent-input"
                            />

                            <input
                                type="text"
                                value={query}
                                onChange={(e) => setQuery(e.target.value)}
                                placeholder="Describe what you'd like ASCENT to investigate..."
                                className="w-full ascent-input"
                            />

                            <button
                                onClick={analyzeStock}
                                disabled={loading}
                                className="
                                    ascent-button
                                    flex
                                    items-center
                                    justify-center
                                    gap-2
                                    ml-auto
                                    px-2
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

                        <>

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
                                <div className="ascent-results-reveal">
                                    {(market || technical) && (
                                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
                                            {market && <MarketCard market={market} />}
                                            {technical && <TechnicalCard technical={technical} />}
                                        </div>
                                    )}

                                    <div className="space-y-6">
                                        {history?.length > 0 && <PriceChartCard history={history} />}

                                        {news && <NewsCard news={news} />}

                                        {analysis && <AnalysisCard analysis={analysis} />}

                                        {risk && <RiskCard risk={risk} />}

                                        {reflection && <ReflectionCard reflection={reflection} />}

                                        {report && (
                                            <ReportCard report={report} reportId={reportId} />
                                        )}
                                    </div>

                                </div>
                            )}

                        </>

                    )}

                </div>

            </main>

        </>
    );
}

export default Dashboard;