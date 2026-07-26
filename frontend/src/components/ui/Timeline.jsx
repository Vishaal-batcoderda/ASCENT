import { CheckCircle2, Circle, Loader2 } from "lucide-react";

const STEPS = [
    "Market Data",
    "Technical Analysis",
    "News Research",
    "AI Analysis",
    "Risk Assessment",
    "Reflection",
    "Investment Report",
];

function Timeline({ completed = 0 }) {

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

            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">

                {STEPS.map((step, index) => {

                    const done = index < completed;
                    const active = index === completed;
                    const last = index === STEPS.length - 1;

                    return (

                        <div
                            key={step}
                            className="flex gap-4"
                        >

                            {/* Icon + Line */}

                            <div className="flex flex-col items-center">
                                {done ? (

                                    <CheckCircle2
                                        size={20}
                                        className="text-[var(--success)]"
                                    />

                                ) : active ? (

                                    <Loader2
                                        size={22}
                                        className="
                                            animate-spin
                                            text-[var(--accent)]
                                        "
                                    />

                                ) : (

                                    <Circle
                                        size={20}
                                        className="text-[var(--text-muted)]"
                                    />

                                )}

                                {!last && (

                                    <div
                                        className="
                                            mt-2
                                            h-8
                                            w-px
                                            bg-[var(--border)]
                                        "
                                    />

                                )}

                            </div>

                            {/* Text */}

                            <div className="pb-8">

                                <p
                                    className={
                                                    done
                                                        ? "font-medium text-[var(--text-primary)]"
                                                        : active
                                                        ? "font-medium text-[var(--accent)]"
                                                        : "text-[var(--text-muted)]"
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