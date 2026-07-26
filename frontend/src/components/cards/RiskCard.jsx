import GlassCard from "../ui/GlassCard";

function RiskCard({ risk }) {

    if (!risk) return null;

    return (

        <GlassCard>

            <div className="mb-7">

                <p className="section-label">
                    RISK
                </p>

                <h2 className="card-title mt-2">
                    Risk Assessment
                </h2>

            </div>

            <div className="space-y-5">

                <div className="border-b border-[var(--border)] pb-4">

                    <p className="text-sm text-[var(--text-secondary)]">
                        Risk Level
                    </p>

                    <p className="mt-1 text-lg font-semibold text-[var(--risk)]">
                        {risk.level}
                    </p>

                </div>

                <div className="border-b border-[var(--border)] pb-4">

                    <p className="text-sm text-[var(--text-secondary)]">
                        Confidence
                    </p>

                    <p className="mt-1 text-[var(--text-primary)]">
                        {risk.confidence}%
                    </p>

                </div>

                <div>

                    <p className="text-sm text-[var(--text-secondary)]">
                        Summary
                    </p>

                    <p className="mt-2 leading-7 text-[var(--text-primary)]">
                        {risk.summary}
                    </p>

                </div>

                {risk.factors?.length > 0 && (

                    <div>

                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Risk Factors
                        </p>

                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">

                            {risk.factors.map((factor, index) => (

                                <li key={index}>
                                    {factor}
                                </li>

                            ))}

                        </ul>

                    </div>

                )}

            </div>

        </GlassCard>

    );

}

export default RiskCard;