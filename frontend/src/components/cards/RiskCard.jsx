import GlassCard from "../ui/GlassCard";

function RiskCard({ risk }) {

    if (!risk || typeof risk !== "object") return null;

    const level = typeof risk.level === "string" && risk.level.trim() !== "Unknown"
        ? risk.level.trim()
        : null;
    const confidence = level && Number.isInteger(risk.confidence)
        && risk.confidence >= 0 && risk.confidence <= 100
        ? risk.confidence
        : null;
    const summary = typeof risk.summary === "string" ? risk.summary.trim() : "";
    const factors = Array.isArray(risk.factors)
        ? risk.factors.filter((factor) => typeof factor === "string" && factor.trim())
        : [];
    if (!level && !summary && factors.length === 0) return null;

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

                {level && (
                    <div className="border-b border-[var(--border)] pb-4">

                        <p className="text-sm text-[var(--text-secondary)]">
                            Risk Level
                        </p>

                        <p className="mt-1 text-lg font-semibold text-[var(--risk)]">
                            {level}
                        </p>

                    </div>
                )}

                {confidence !== null && (
                    <div className="border-b border-[var(--border)] pb-4">

                        <p className="text-sm text-[var(--text-secondary)]">
                            Confidence
                        </p>

                        <p className="mt-1 text-[var(--text-primary)]">
                            {confidence}%
                        </p>

                    </div>
                )}

                {summary && (
                    <div>

                        <p className="text-sm text-[var(--text-secondary)]">
                            Summary
                        </p>

                        <p className="mt-2 leading-7 text-[var(--text-primary)]">
                            {summary}
                        </p>

                    </div>
                )}

                {factors.length > 0 && (

                    <div>

                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Risk Factors
                        </p>

                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">

                            {factors.map((factor, index) => (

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