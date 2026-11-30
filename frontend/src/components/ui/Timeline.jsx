import { CheckCircle2, Circle, Loader2 } from "lucide-react";

const AGENT_LABELS = {
    market: "Market Data",
    technical: "Technical Analysis",
    news: "News Research",
    analysis: "AI Analysis",
    risk: "Risk Assessment",
    reflection: "Reflection",
    report: "Investment Report",
};

function Timeline({
    agents = [],
    completed = 0,
    finished = false
}) {

    return (

        <div className="mb-10">

            <div className="mb-6">

                <p className="section-label">
                    PIPELINE
                </p>

                <h2 className="section-title">
                    Analysis Progress
                </h2>

            </div>

            <div className="rounded-2xl border border-(--border) bg-(--surface) p-6">

                {agents.map((agent, index) => {

                    const step = AGENT_LABELS[agent] ?? agent;

                    const done = index < completed;
                    const active = !finished && index === completed;
                    const last = index === agents.length - 1;

                    return (

                        <div
                            key={agent}
                            className="flex gap-4"
                        >

                            {/* Icon + Line */}

                            <div className="flex flex-col items-center">
                                {done ? (

                                    <CheckCircle2
                                        size={20}
                                        className="text-(--success)"
                                    />

                                ) : active ? (

                                    <Loader2
                                        size={22}
                                        className="
                                            animate-spin
                                            text-(--accent)
                                        "
                                    />

                                ) : (

                                    <Circle
                                        size={20}
                                        className="text-(--text-muted)"
                                    />

                                )}

                                {!last && (

                                    <div
                                        className="
                                            mt-2
                                            h-8
                                            w-px
                                            bg-(--border)
                                        "
                                    />

                                )}

                            </div>

                            {/* Text */}

                            <div className={last ? "pb-0" : "pb-8"}>

                                <p
                                    className={
                                                    done
                                                        ? "font-medium text-(--text-primary)"
                                                        : active
                                                        ? "font-medium text-(--accent)"
                                                        : "text-(--text-muted)"
                                                }
                                >
                                    {step}
                                </p>

                            </div>

                        </div>

                    );

                })}

            </div>

        </div>

    );

}

export default Timeline;