import {
    motion,
    useMotionValueEvent,
    useScroll,
    useSpring,
    useReducedMotion,
    useMotionValue,
    useTransform,
    AnimatePresence
} from "framer-motion";

import { useRef, useState } from "react";

import {
    Workflow,
    ArrowDown,
    ArrowRight,
    Check,
    Database,
    BarChart3,
    Newspaper,
    Brain,
    ShieldAlert,
    ScanSearch,
    FileText,
} from "lucide-react";



const AGENTS = [
    {
        id: "planner",
        name: "Planner",
        icon: Workflow,
        label: "WORKFLOW SELECTION",
        description: "Determines which research agents are relevant to the question, rather than running every agent for every request.",
        receives: "The company ticker and the original research question.",
        produces: "A research execution plan.",
        runsWhen: "At the start of a research request.",
    },
    {
        id: "market",
        runsWhen: "When current market facts or historical prices are needed.",
        name: "Market Data",
        icon: Database,
        label: "FOUNDATION",
        description:
            "Establishes the factual market baseline for the company being researched.",
        receives:
            "Ticker, analysis period and market-data requirements.",
        produces:
            "Current price, company information, trading volume and historical price data.",
    },
    {
        id: "technical",
        runsWhen: "When the question concerns price trends, momentum or technical indicators.",
        name: "Technical Analysis",
        icon: BarChart3,
        label: "MEASUREMENT",
        description:
            "Transforms historical price data into measurable technical signals.",
        receives:
            "Historical market prices and configured indicator windows.",
        produces:
            "SMA, EMA, RSI, MACD and Bollinger Band analysis.",
    },
    {
        id: "news",
        runsWhen: "When recent events or external developments are relevant.",
        name: "News Research",
        icon: Newspaper,
        label: "CONTEXT",
        description:
            "Adds relevant external context that may influence the company's outlook.",
        receives:
            "Company identity and the research question.",
        produces:
            "Recent news findings and relevant market context.",
    },
    {
        id: "analysis",
        runsWhen: "When available evidence needs interpretation or synthesis.",
        name: "AI Analysis",
        icon: Brain,
        label: "SYNTHESIS",
        description:
            "Combines the available evidence into a structured interpretation.",
        receives:
            "Market data, technical findings, news and the original research question.",
        produces:
            "A reasoned assessment of the company's current outlook.",
    },
    {
        id: "risk",
        runsWhen: "When downside exposure or uncertainty needs assessment.",
        name: "Risk Assessment",
        icon: ShieldAlert,
        label: "CHALLENGE",
        description:
            "Examines the analysis for downside factors, uncertainty and potential risks.",
        receives:
            "Market evidence and the preceding analytical findings.",
        produces:
            "Key risks, risk level, confidence and supporting observations.",
    },
    {
        id: "reflection",
        runsWhen: "When analytical findings need critical review.",
        name: "Reflection",
        icon: ScanSearch,
        label: "REVIEW",
        description:
            "Critically reviews the research for weaknesses, gaps and unsupported conclusions.",
        receives:
            "The analysis and risk assessment produced by the earlier stages.",
        produces:
            "Overall quality, confidence, strengths, weaknesses and self-correction.",
    },
    {
        id: "report",
        runsWhen: "When a structured research report is requested or required by the workflow.",
        name: "Investment Report",
        icon: FileText,
        label: "RESEARCH ARTIFACT",
        description:
            "Synthesizes the complete research pipeline into one structured investment report.",
        receives:
            "Evidence, analysis, risk assessment and reflection.",
        produces:
            "The final research artifact presented to the user.",
    },
];

function AgentRail({ agents, activeIndex, illuminatedIndex, progress, onSelect, scenario, showExamplesLink = false }) {
    const isScenario = scenario !== undefined;
    if (isScenario) {
        return (
            <ol aria-label="Example execution plan" className="space-y-0">
                {agents.map((item, index) => {
                    const planner = item.id === "planner";
                    const selected = scenario.selected.includes(item.id);
                    const included = planner || scenario.resolved.includes(item.id);
                    const next = agents[index + 1];
                    const connected = included && next && scenario.resolved.includes(next.id);
                    const status = planner ? "Plans" : selected ? "Selected" : included ? "Added" : "Not needed";
                    return (
                        <li key={item.id} className="relative flex min-h-14 items-start gap-3 py-3">
                            {next && <span aria-hidden="true" className={`absolute left-[9px] top-[22px] h-full border-l-2 ${connected ? "border-[#D6A84F]" : "border-dashed border-[var(--border)]"}`} />}
                            <span aria-hidden="true" className={`relative z-10 flex h-5 w-5 shrink-0 items-center justify-center border-2 ${planner ? "rounded-md" : "rounded-full"} ${included ? "border-[#D6A84F] bg-[#D6A84F] text-black" : "border-dashed border-[var(--text-secondary)] bg-[var(--surface)]"}`}>
                                {selected && <Check size={13} strokeWidth={3} />}
                                {planner && <Workflow size={13} />}
                            </span>
                            <div className="min-w-0 flex-1">
                                <p className={`text-sm ${included ? "font-medium text-[var(--text-primary)]" : "text-[var(--text-secondary)]"}`}>{item.name}</p>
                                {included && !planner && !selected && scenario.neededBy[item.id] && <p className="mt-1 text-xs text-[var(--text-secondary)]">Needed by {scenario.neededBy[item.id]}</p>}
                            </div>
                            <span className="shrink-0 text-xs text-[var(--text-secondary)]">{status}</span>
                        </li>
                    );
                })}
            </ol>
        );
    }
    return (
        <div className="relative">
        
            {/* Background line */}
        
            <div className="
                absolute left-[9px]
                top-[84px] bottom-7
                w-[2px]
                bg-[var(--border)]
            "/>
        
            {/* Golden progress line */}
        
            <motion.div
                style={{
                    scaleY: progress,
                    transformOrigin: "top",
                }}
                className="
                    absolute left-[9px]
                    top-[84px] bottom-7
                    w-[2px]
                    bg-[#D6A84F]
                "
            />
        
            {agents.map((item, index) => {
        
                const active =
                    index === activeIndex;
        
                const visited = item.id !== "planner" && index <= illuminatedIndex;
        
                return (
                    <button
                        key={item.id}
                        type="button"
                        onClick={() => onSelect(index)}
                        aria-current={active ? "true" : undefined}
                        className="
                            relative flex h-14
                            w-[calc(100%+24px)]
                            -mx-3 px-3
                            items-center gap-4
                            cursor-pointer text-left
                            rounded-lg
                            transition-colors duration-200
                            hover:bg-(--surface)
                        "
                    >
        
                        <div className={`
                            z-10 h-5 w-5
                            shrink-0
                            border-2
                            ${item.id === "planner" ? "rounded-md" : "rounded-full"}
                            transition-colors duration-200
                            motion-reduce:transition-none
                            ${item.id === "planner" && active ? "border-[#D6A84F] bg-[var(--bg)]" : visited
                                ? "border-[#D6A84F] bg-[#D6A84F]"
                                : "border-[var(--border)] bg-[var(--bg)]"
                            }
                        `}/>
        
                        <span className={`
                            text-sm
                            ${active
                                ? "font-semibold text-[var(--text-primary)]"
                                : "text-[var(--text-secondary)]"
                            }
                        `}>
                            {item.name}
                        </span>
        
                    </button>
                );
            })}
            {showExamplesLink && (
                <a href="#planner-examples" className="absolute top-full mt-3 block text-sm font-semibold text-[var(--text-primary)] underline underline-offset-4">
                    Interactive examples <ArrowDown size={14} className="inline" aria-hidden="true" />
                </a>
            )}
        </div>
    );
}

const EXAMPLES = [
    { id: "news", ticker: "AAPL", title: "Latest news", prompt: "Summarize the latest Apple news.", selected: ["news"], resolved: ["news"], neededBy: {}, explanation: "News Research can run independently. No other research agents are needed." },
    { id: "technical", ticker: "TSLA", title: "RSI analysis", prompt: "Show RSI of TSLA.", selected: ["technical"], resolved: ["market", "technical"], neededBy: { market: "Technical Analysis" }, explanation: "Technical Analysis needs historical prices, so ASCENT automatically adds Market Data before it." },
    { id: "report", ticker: "NVDA", title: "Full report", prompt: "Give me a complete investment report for NVIDIA.", selected: ["report"], resolved: ["market", "technical", "news", "analysis", "risk", "reflection", "report"], neededBy: { market: "Technical Analysis", technical: "AI Analysis", news: "AI Analysis", analysis: "Risk Assessment", risk: "Reflection", reflection: "Investment Report" }, explanation: "A complete investment report requires all six preceding research stages. ASCENT automatically resolves the entire dependency chain." },
];

function Methodology() {
    const [exampleId, setExampleId] = useState("technical");
    const example = EXAMPLES.find((item) => item.id === exampleId) ?? EXAMPLES[1];
    const timelineRef = useRef(null);
    const [activeIndex, setActiveIndex] = useState(0);
    const [direction, setDirection] = useState(1);
    const previousIndex = useRef(0);

    const updateActiveAgent = (index) => {
        if (index === previousIndex.current) return;

        setDirection(index > previousIndex.current ? 1 : -1);
        previousIndex.current = index;
        setActiveIndex(index);
    };

    const [illuminatedIndex, setIlluminatedIndex] = useState(0);

    const targetProgress = useMotionValue(0);
    const reduceMotion = useReducedMotion();

    const { scrollYProgress } = useScroll({
        target: timelineRef,
        offset: ["start start", "end end"],
    });

    const lineProgress = useSpring(targetProgress, {
        stiffness: 170,
        damping: 26,
        mass: 1,
    });

    // The Planner is a gate, not part of the research progress spine.
    const firstResearchProgress = 1 / (AGENTS.length - 1);
    const railProgress = useTransform(lineProgress, [firstResearchProgress, 1], [0, 1]);
    const rawRailProgress = useTransform(scrollYProgress, [firstResearchProgress, 1], [0, 1]);

    useMotionValueEvent(lineProgress, "change", (latest) => {
        setIlluminatedIndex(
            Math.floor(
                Math.max(0, Math.min(1, latest))
                * (AGENTS.length - 1) + 0.2
            )
        );
    });

    useMotionValueEvent(
        scrollYProgress,
        "change",
        (latest) => {
            const index = Math.round(
                latest * (AGENTS.length - 1)
            );

            updateActiveAgent(
                Math.max(
                    0,
                    Math.min(AGENTS.length - 1, index)
                )
            );

            targetProgress.set(latest);
        }
    );
    const navigateToAgent = (index) => {
        const timeline = timelineRef.current;

        if (!timeline) return;

        const start =
            timeline.getBoundingClientRect().top + window.scrollY;

        const scrollDistance =
            timeline.offsetHeight - window.innerHeight;

        const target =
            start + (index / (AGENTS.length - 1)) * scrollDistance;

        updateActiveAgent(index);

        window.scrollTo({
            top: target,
            behavior: "instant",
        });
    };

    const agent = AGENTS[activeIndex];
    const Icon = agent.icon;

    return (
        <main className="min-h-screen bg-[var(--bg)]">

            {/* INTRO */}

            <section className="mx-auto max-w-5xl px-8 pb-8 pt-16">

                <p className="section-label">
                    METHODOLOGY
                </p>

                <h1 className="page-title mt-3 max-w-3xl">
                    How ASCENT researches a company.
                </h1>

                <p className="page-subtitle mt-5 max-w-2xl">
                    ASCENT separates investment research into
                    specialized stages, allowing evidence,
                    analysis, risk and reflection to build
                    toward one final research artifact. The Planner selects the relevant agents for each question; not every agent runs every time.
                </p>
                <a href="#planner-examples" className="mt-6 inline-block text-sm font-semibold text-[var(--text-primary)] underline underline-offset-4">
                    Explore interactive examples <ArrowDown size={14} className="inline" aria-hidden="true" />
                </a>
            </section>

            {/* SCROLL TRACK */}

            <section
                ref={timelineRef}
                className="relative mx-auto max-w-6xl"
                style={{
                    height: `${100 + (AGENTS.length - 1) * 30}vh`,
                }}
            >

                {/* PINNED CONTENT */}

                <div className="
                    sticky top-0
                    flex h-screen items-center
                    px-8
                ">

                    <div className="
                        grid w-full
                        grid-cols-[240px_minmax(0,1fr)]
                        items-center gap-12
                    ">

                        <AgentRail
                            agents={AGENTS}
                            activeIndex={activeIndex}
                            illuminatedIndex={reduceMotion ? activeIndex : illuminatedIndex}
                            progress={reduceMotion ? rawRailProgress : railProgress}
                            onSelect={navigateToAgent}
                            showExamplesLink
                        />

                        {/* RIGHT DETAIL PANEL */}

                        <div className="
                            rounded-2xl
                            border border-[var(--border)]
                            bg-[var(--surface)]
                            p-8
                            min-h-[440px]
                        ">
                            <AnimatePresence
                                    mode="wait"
                                    initial={false}
                                    custom={direction}
                                >
                                    <motion.div
                                        key={agent.id}
                                        custom={direction}
                                        variants={{
                                            enter: (dir) => ({
                                                opacity: reduceMotion ? 1 : 0,
                                                y: reduceMotion ? 0 : dir * 20,
                                            }),
                                            center: {
                                                opacity: 1,
                                                y: 0,
                                            },
                                            exit: (dir) => ({
                                                opacity: reduceMotion ? 1 : 0,
                                                y: reduceMotion ? 0 : dir * -20,
                                            }),
                                        }}
                                        initial="enter"
                                        animate="center"
                                        exit="exit"
                                        transition={{
                                            duration: reduceMotion ? 0 : 0.18,
                                            ease: "easeOut",
                                        }}
                                    >
                                    <p className="section-label">
                                        {agent.label}
                                    </p>

                                    <div className="mt-4 flex items-center gap-4">

                                        <div className="
                                            flex h-11 w-11
                                            shrink-0 items-center
                                            justify-center rounded-xl
                                            border border-[var(--border)]
                                            text-[#D6A84F]
                                        ">
                                            <Icon
                                                size={22}
                                                strokeWidth={1.7}
                                            />
                                        </div>

                                        <h2 className="card-title">
                                            {agent.name}
                                        </h2>

                                    </div>

                                    <p className="
                                        mt-6 text-lg leading-8
                                        text-[var(--text-primary)]
                                    ">
                                        {agent.description}
                                    </p>

                                    <div className="
                                        mt-7 grid gap-6
                                        border-t border-[var(--border)]
                                        pt-6 md:grid-cols-2
                                    ">

                                        <div>
                                            <p className="section-label">
                                                RECEIVES
                                            </p>

                                            <p className="
                                                mt-2 text-sm leading-6
                                                text-[var(--text-secondary)]
                                            ">
                                                {agent.receives}
                                            </p>
                                        </div>

                                        <div>
                                            <p className="section-label">
                                                PRODUCES
                                            </p>

                                            <p className="
                                                mt-2 text-sm leading-6
                                                text-[var(--text-secondary)]
                                            ">
                                                {agent.produces}
                                            </p>
                                        </div>

                                    </div>
                                    <div className="mt-6 border-t border-[var(--border)] pt-4">
                                        <p className="section-label">RUNS WHEN</p>
                                        <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                                            {agent.runsWhen}
                                        </p>
                                    </div>
                                </motion.div>
                            </AnimatePresence>
                        </div>

                    </div>

                </div>

            </section>

            <section id="planner-examples" className="mx-auto max-w-6xl scroll-mt-16 px-4 pb-24 pt-6 sm:px-8">
                <p className="section-label">INTERACTIVE EXAMPLES</p>
                <h2 className="page-title mt-3">Not every question needs every agent.</h2>
                <p className="page-subtitle mt-4 max-w-2xl">Pick a question. See which agents the Planner chooses, and which it has to add.</p>
                <div className="mt-8 rounded-2xl border border-[var(--border)] bg-[var(--surface)]">
                    <div className="p-4 sm:p-6">
                        <fieldset>
                            <legend className="section-label mb-4">ASK</legend>
                            <div className="grid gap-3 md:grid-cols-3">
                                {EXAMPLES.map((item) => (
                                    <label key={item.id} className={`relative flex min-h-28 cursor-pointer flex-col gap-3 rounded-xl border-2 p-4 transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-[var(--text-primary)] motion-reduce:transition-none ${exampleId === item.id ? "border-[var(--text-primary)] bg-[var(--bg)]" : "border-[var(--border)]"}`}>
                                        <input
                                            type="radio"
                                            name="planner-example"
                                            value={item.id}
                                            checked={exampleId === item.id}
                                            onChange={() => setExampleId(item.id)}
                                            onMouseDown={(e) => {
                                                e.preventDefault();
                                                e.currentTarget.focus({ preventScroll: true });
                                            }}
                                            className="absolute inset-0 m-0 h-full w-full cursor-pointer opacity-0"
                                        />
                                        <span className="flex items-center justify-between gap-2">
                                            <span className="rounded border border-[var(--border)] px-2 py-1 font-mono text-xs text-[var(--text-primary)]">{item.ticker}</span>
                                            {exampleId === item.id && <Check size={18} className="text-[var(--text-primary)]" aria-hidden="true" />}
                                        </span>
                                        <span className="font-medium text-[var(--text-primary)]">{item.title}</span>
                                        <span className="flex items-center gap-2">
                                            <span className="flex flex-1 gap-1" aria-hidden="true">
                                                {Array.from({ length: 7 }, (_, index) => <span key={index} className={`h-2 flex-1 rounded-sm ${index < item.resolved.length ? "bg-[#22C55E]" : "bg-[#D1D5DB]"}`} />)}
                                            </span>
                                            <span className="text-xs tabular-nums text-[var(--text-secondary)]">{item.resolved.length}/7 agents</span>
                                        </span>
                                    </label>
                                ))}
                            </div>
                        </fieldset>
                        <p className="mt-4 text-sm text-[var(--text-secondary)]">“{example.prompt}”</p>
                    </div>
                    <div className="grid border-t border-[var(--border)] md:grid-cols-2">
                        <div className="order-2 min-w-0 border-t border-[var(--border)] p-4 sm:p-6 md:order-1 md:border-t-0">
                            <p className="section-label mb-3">EXECUTION PLAN</p>
                            <AgentRail agents={AGENTS} scenario={example} />
                        </div>
                        <div className="order-1 min-w-0 p-4 sm:p-6 md:order-2 md:border-l md:border-[var(--border)]">
                            <p className="section-label">WHY</p>
                            <p className="mt-4 font-mono text-4xl font-semibold tracking-tight text-[var(--text-primary)] sm:text-5xl">{example.resolved.length} <span className="text-2xl font-normal text-[var(--text-secondary)]">of 7</span></p>
                            <p className="mt-2 text-sm text-[var(--text-secondary)]">Research agents run</p>
                            <p className="mt-5 text-base leading-7 text-[var(--text-primary)]">{example.explanation}</p>
                            <div className="mt-6 rounded-xl border border-[var(--border)] bg-[var(--bg)] p-4">
                                <p className="section-label">RECORDED PLANNER OUTPUT</p>
                                <code className="mt-3 block whitespace-pre-wrap break-all text-xs leading-6 text-[var(--text-primary)]">{JSON.stringify({ agents: example.selected })}</code>
                                <p className="section-label mt-4">RESOLVED EXECUTION PLAN</p>
                                <code className="mt-2 block whitespace-pre-wrap break-all text-xs leading-6 text-[var(--text-primary)]">{JSON.stringify(example.resolved)}</code>
                            </div>
                        </div>
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border)] p-4 sm:px-6">
                        <p className="text-xs leading-5 text-[var(--text-secondary)]">Recorded responses. No live API calls.</p>
                        <a href="/research" className="inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-[var(--text-primary)] underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-4">Run your own question <ArrowRight size={16} aria-hidden="true" /></a>
                    </div>
                    <p role="status" className="sr-only">{example.title}: {example.resolved.length} of 7 research agents run.</p>
                </div>
            </section>
        </main>
    );
}

export default Methodology;