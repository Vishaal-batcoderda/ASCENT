import GlassCard from "../ui/GlassCard";

function ReflectionCard({ reflection }) {

    if (!reflection) return null;

    return (

        <GlassCard>

            <div className="mb-7">

                <p className="section-label">
                    REFLECTION
                </p>

                <h2 className="card-title mt-2">
                    Reflection
                </h2>

            </div>

            <div className="space-y-5">

                <div className="border-b border-[var(--border)] pb-4">

                    <p className="text-sm text-[var(--text-secondary)]">
                        Overall Quality
                    </p>

                    <p className="mt-1 font-semibold text-[var(--text-primary)]">
                        {reflection.overall_quality}
                    </p>

                </div>

                <div className="border-b border-[var(--border)] pb-4">

                    <p className="text-sm text-[var(--text-secondary)]">
                        Confidence
                    </p>

                    <p className="mt-1 text-[var(--text-primary)]">
                        {reflection.confidence}%
                    </p>

                </div>

                <div>

                    <p className="text-sm text-[var(--text-secondary)]">
                        Summary
                    </p>

                    <p className="mt-2 leading-7 text-[var(--text-primary)]">
                        {reflection.summary}
                    </p>

                </div>

                {reflection.strengths?.length > 0 && (

                    <div>

                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Strengths
                        </p>

                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">

                            {reflection.strengths.map((item, i) => (

                                <li key={i}>
                                    {item}
                                </li>

                            ))}

                        </ul>

                    </div>

                )}

                {reflection.weaknesses?.length > 0 && (

                    <div>

                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Weaknesses
                        </p>

                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">

                            {reflection.weaknesses.map((item, i) => (

                                <li key={i}>
                                    {item}
                                </li>

                            ))}

                        </ul>

                    </div>

                )}

            </div>

        </GlassCard>

    );

}

export default ReflectionCard;