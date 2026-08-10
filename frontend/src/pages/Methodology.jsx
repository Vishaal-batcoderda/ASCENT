import {
    motion,
    useMotionValueEvent,
    useScroll,
    useSpring,
} from "framer-motion";
import { useRef, useState } from "react";

import {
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
        number: "01",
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
        number: "02",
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
        number: "03",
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
        number: "04",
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
        number: "05",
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
        number: "06",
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
        number: "07",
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

function Methodology() {

    const containerRef = useRef(null);

    const { scrollYProgress } = useScroll({
        target: containerRef,
        offset: ["start start", "end end"],
    });

    const lineProgress = useSpring(scrollYProgress, {
        stiffness: 100,
        damping: 25,
        mass: 0.5,
    });

    return (
        <main
            ref={containerRef}
            className="min-h-screen bg-[var(--bg)]"
        >

            {/* Intro */}

            <section className="mx-auto max-w-5xl px-8 pb-24 pt-16">

                <p className="section-label">
                    METHODOLOGY
                </p>

                <h1 className="page-title mt-3 max-w-3xl">
                    How ASCENT researches a company.
                </h1>

                <p className="page-subtitle mt-5 max-w-2xl">
                    ASCENT separates investment research into specialized
                    stages, allowing evidence, analysis, risk and reflection
                    to build toward one final research artifact.
                </p>

            </section>


            {/* Timeline */}

            <section
                className="
                    relative
                    mx-auto
                    max-w-6xl
                    px-8
                    pb-48
                "
            >

                {/* Timeline */}

                <div className="relative">

                    {/* Timeline spine */}

                    <div
                        className="
        absolute
        left-[55px]
        top-[58px]
        w-px
        bg-[var(--border)]
    "
                        style={{
                            height: `${(AGENTS.length - 1) * 620}px`,
                        }}
                    />

                    {/* Golden progress spine */}

                    <motion.div
                        style={{
                            scaleY: lineProgress,
                            transformOrigin: "top",
                            height: `${(AGENTS.length - 1) * 620}px`,
                        }}
                        className="
                            absolute
                            left-[55px]
                            top-[58px]
                            w-[2px]
                            bg-[#D6A84F]
                        "
                    />

                    {AGENTS.map((agent, index) => (

                        <AgentStep
                            key={agent.name}
                            agent={agent}
                            index={index}
                            scrollProgress={lineProgress}
                        />

                    ))}

                </div>

            </section>

        </main>
    );
}


function AgentStep({
    agent,
    index,
    scrollProgress,
}) {

    const Icon = agent.icon;

    const [activated, setActivated] = useState(false);
    const [cardVisible, setCardVisible] = useState(false);

    /*
        The card appears slightly BEFORE the golden line
        reaches the node.

        This gives the user time to read the card while
        the pipeline is approaching that stage.
    */

    const nodeThreshold =
        index / (AGENTS.length - 1);

    const cardThreshold =
        index === 0
            ? 0
            : Math.max(
                0,
                nodeThreshold - 0.045
            );

    useMotionValueEvent(
        scrollProgress,
        "change",
        (latest) => {

            // Node activates when the golden line reaches it.

            if (
                !activated &&
                latest >= nodeThreshold
            ) {
                setActivated(true);
            }

            // Card appears slightly before the node.

            if (
                !cardVisible &&
                latest >= cardThreshold
            ) {
                setCardVisible(true);
            }

        }
    );
    const burstDuration = 0.65 + index * 0.07;
    return (

        <div
            className="
                relative
                min-h-[620px]
                pl-20
                md:pl-28
            "
        >

            {/* NODE */}

            <div
                className="
                    absolute
                    left-[55px]
                    top-[48px]
                    z-20
                    -translate-x-1/2
                "
            >

                {/* GOLD BURST */}

                {activated && (

                    <>
                        {/* Outer ring */}

                        <motion.div
                            initial={{
                                scale: 0.4,
                                opacity: 0.9,
                            }}
                            animate={{
                                scale: 3,
                                opacity: 0,
                            }}
                            transition={{
                                duration: burstDuration,
                                ease: [0.22, 1, 0.36, 1],
                            }}
                            className="
                                absolute
                                inset-0
                                rounded-full
                                border-2
                                border-[#D6A84F]
                            "
                        />

                        {/* Inner glow */}

                        <motion.div
                            initial={{
                                scale: 0.5,
                                opacity: 0.75,
                            }}
                            animate={{
                                scale: 2.2,
                                opacity: 0,
                            }}
                            transition={{
                                duration: burstDuration * 0.8,
                                delay: 0.05,
                                ease: "easeOut",
                            }}
                            className="
                                absolute
                                inset-0
                                rounded-full
                                bg-[#D6A84F]
                            "
                        />
                    </>

                )}


                {/* MAIN NODE */}

                <motion.div
                    animate={
                        activated
                            ? {
                                scale: [1, 1.25, 1],
                            }
                            : {
                                scale: 1,
                            }
                    }
                    transition={{
                        duration: burstDuration,
                        ease: [0.22, 1, 0.36, 1],
                    }}
                    className={`
                        relative
                        flex
                        h-5
                        w-5
                        items-center
                        justify-center
                        rounded-full
                        border-2
                        transition-all
                        duration-1000
                        ease-out
                        ${activated
                            ? `
                                    border-[#D6A84F]
                                    bg-[#D6A84F]
                                `
                            : `
                                    border-[var(--text-primary)]
                                    bg-[var(--bg)]
                                `
                        }
                    `}
                >

                    {/* Inner dot */}

                    <motion.div
                        initial={{
                            scale: 0,
                            opacity: 0,
                        }}
                        animate={{
                            scale: activated ? 1 : 0,
                            opacity: activated ? 1 : 0,
                        }}
                        transition={{
                            duration: 0.45,
                            ease: "easeOut",
                        }}
                        className="
                            h-1.5
                            w-1.5
                            rounded-full
                            bg-[var(--bg)]
                        "
                    />

                </motion.div>

            </div>


            {/* AGENT CONTENT */}

            <motion.div
                initial={{
                    opacity: 0,
                    x: 35,
                    y: 8,
                }}
                animate={
                    cardVisible
                        ? {
                            opacity: 1,
                            x: 0,
                            y: 0,
                        }
                        : {
                            opacity: 0,
                            x: 35,
                            y: 8,
                        }
                }
                transition={{
                    duration: 0.6,
                    ease: [0.22, 1, 0.36, 1],
                }}
                className="pt-8"
            >

                <p className="section-label">
                    {agent.number} / {agent.label}
                </p>


                <div className="mt-3 flex items-center gap-4">

                    <div
                        className="
                            flex
                            h-11
                            w-11
                            shrink-0
                            items-center
                            justify-center
                            rounded-xl
                            border
                            border-[var(--border)]
                            bg-[var(--surface)]
                            text-[var(--text-primary)]
                        "
                    >

                        <Icon
                            size={20}
                            strokeWidth={1.7}
                        />

                    </div>

                    <h2 className="card-title">
                        {agent.name}
                    </h2>

                </div>


                {/* EXPLANATION CARD */}

                <div
                    className="
                        mt-8
                        max-w-3xl
                        rounded-2xl
                        border
                        border-[var(--border)]
                        bg-[var(--surface)]
                        p-7
                        shadow-sm
                    "
                >

                    <p
                        className="
                            text-lg
                            leading-8
                            text-[var(--text-primary)]
                        "
                    >
                        {agent.description}
                    </p>


                    <div
                        className="
                            mt-7
                            grid
                            gap-6
                            border-t
                            border-[var(--border)]
                            pt-6
                            md:grid-cols-2
                        "
                    >

                        <div>

                            <p className="section-label">
                                RECEIVES
                            </p>

                            <p
                                className="
                                    mt-2
                                    text-sm
                                    leading-6
                                    text-[var(--text-secondary)]
                                "
                            >
                                {agent.receives}
                            </p>

                        </div>


                        <div>

                            <p className="section-label">
                                PRODUCES
                            </p>

                            <p
                                className="
                                    mt-2
                                    text-sm
                                    leading-6
                                    text-[var(--text-secondary)]
                                "
                            >
                                {agent.produces}
                            </p>

                        </div>

                    </div>

                </div>

            </motion.div>

        </div>
    );
}

export default Methodology;