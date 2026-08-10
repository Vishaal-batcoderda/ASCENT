import {
    Brain,
    ShieldCheck,
    GitBranch,
    FileText,
} from "lucide-react";

const PRINCIPLES = [
    {
        icon: GitBranch,
        title: "Structured research",
        description:
            "ASCENT breaks investment research into specialized stages instead of treating analysis as a single AI response.",
    },
    {
        icon: Brain,
        title: "Specialized agents",
        description:
            "Each research stage has a focused responsibility, allowing market evidence, technical signals, analysis, risk and reflection to work together.",
    },
    {
        icon: ShieldCheck,
        title: "Evidence before verdict",
        description:
            "ASCENT is designed to make the reasoning process more transparent by separating evidence, interpretation, risk and review.",
    },
    {
        icon: FileText,
        title: "Research as an artifact",
        description:
            "The final output is preserved as a structured research report that can be reviewed, saved and exported.",
    },
];

function About() {
    return (
        <main className="min-h-screen bg-[var(--bg)]">

            {/* Hero */}

            <section className="mx-auto max-w-5xl px-8 pb-24 pt-16">

                <p className="section-label">
                    ABOUT ASCENT
                </p>

                <h1 className="page-title mt-3 max-w-3xl">
                    A research instrument for
                    structured AI-assisted analysis.
                </h1>

                <p className="page-subtitle mt-6 max-w-2xl">
                    ASCENT is a multi-agent investment research platform
                    designed to turn market evidence into a structured,
                    reviewable research artifact.
                </p>

            </section>


            {/* Philosophy */}

            <section className="mx-auto max-w-5xl px-8 pb-24">

                <div
                    className="
                        max-w-3xl
                        border-l-2
                        border-[var(--judgment)]
                        pl-7
                    "
                >

                    <p
                        className="
                            text-xl
                            leading-9
                            text-[var(--text-primary)]
                        "
                    >
                        Instead of asking one model to produce an investment
                        opinion from start to finish, ASCENT separates the
                        research process into specialized stages. Evidence is
                        gathered first, interpreted next, challenged for risk,
                        reviewed, and finally synthesized into one report.
                    </p>

                </div>

            </section>


            {/* Principles */}

            <section className="mx-auto max-w-5xl px-8 pb-24">

                <p className="section-label">
                    DESIGN PRINCIPLES
                </p>

                <h2 className="card-title mt-3">
                    Built around the research process.
                </h2>

                <div className="mt-8 grid gap-5 md:grid-cols-2">

                    {PRINCIPLES.map((item) => {

                        const Icon = item.icon;

                        return (
                            <div
                                key={item.title}
                                className="
                                    rounded-2xl
                                    border
                                    border-[var(--border)]
                                    bg-[var(--surface)]
                                    p-7
                                "
                            >

                                <div
                                    className="
                                        flex
                                        h-11
                                        w-11
                                        items-center
                                        justify-center
                                        rounded-xl
                                        border
                                        border-[var(--border)]
                                        bg-[var(--card)]
                                        text-[var(--text-primary)]
                                    "
                                >
                                    <Icon
                                        size={20}
                                        strokeWidth={1.7}
                                    />
                                </div>

                                <h3
                                    className="
                                        mt-5
                                        text-lg
                                        font-semibold
                                        text-[var(--text-primary)]
                                    "
                                >
                                    {item.title}
                                </h3>

                                <p
                                    className="
                                        mt-3
                                        text-sm
                                        leading-7
                                        text-[var(--text-secondary)]
                                    "
                                >
                                    {item.description}
                                </p>

                            </div>
                        );
                    })}

                </div>

            </section>


            {/* Pipeline */}

            <section className="mx-auto max-w-5xl px-8 pb-32">

                <div
                    className="
                        rounded-2xl
                        border
                        border-[var(--border)]
                        bg-[var(--surface)]
                        p-8
                    "
                >

                    <p className="section-label">
                        THE PIPELINE
                    </p>

                    <div className="mt-6 flex flex-wrap items-center gap-3">

                        {[
                            "Market",
                            "Technical",
                            "News",
                            "Analysis",
                            "Risk",
                            "Reflection",
                            "Report",
                        ].map((stage, index) => (
                            <div
                                key={stage}
                                className="flex items-center gap-3"
                            >

                                <span
                                    className="
                                        rounded-lg
                                        border
                                        border-[var(--border)]
                                        bg-[var(--card)]
                                        px-3
                                        py-2
                                        text-sm
                                        text-[var(--text-primary)]
                                    "
                                >
                                    {stage}
                                </span>

                                {index < 6 && (
                                    <span className="text-[var(--text-muted)]">
                                        →
                                    </span>
                                )}

                            </div>
                        ))}

                    </div>

                </div>

            </section>

        </main>
    );
}

export default About;