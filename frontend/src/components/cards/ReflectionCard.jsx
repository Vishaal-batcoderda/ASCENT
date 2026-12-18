import GlassCard from "../ui/GlassCard";

function ReflectionCard({ reflection }) {

    if (!reflection || typeof reflection !== "object") return null;

    const quality = typeof reflection.overall_quality === "string"
        && reflection.overall_quality.trim() !== "Unknown"
        ? reflection.overall_quality.trim()
        : null;
    const confidence = quality && Number.isInteger(reflection.confidence)
        && reflection.confidence >= 0 && reflection.confidence <= 100
        ? reflection.confidence
        : null;
    const summary = typeof reflection.summary === "string"
        ? reflection.summary.trim()
        : "";
    const listItems = (key) => Array.isArray(reflection[key])
        ? reflection[key].filter((item) => typeof item === "string" && item.trim())
        : [];
    const strengths = listItems("strengths");
    const weaknesses = listItems("weaknesses");
    const missingInformation = listItems("missing_information");
    const verdict = typeof reflection.verdict === "string"
        ? reflection.verdict.trim()
        : "";
    if (
        !quality
        && !summary
        && !strengths.length
        && !weaknesses.length
        && !missingInformation.length
        && !verdict
    ) return null;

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

                {quality && (
                    <div className="border-b border-[var(--border)] pb-4">

                        <p className="text-sm text-[var(--text-secondary)]">
                            Overall Quality
                        </p>

                        <p className="mt-1 font-semibold text-[var(--text-primary)]">
                            {quality}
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

                {strengths.length > 0 && (

                    <div>

                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Strengths
                        </p>

                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">

                            {strengths.map((item, i) => (

                                <li key={i}>
                                    {item}
                                </li>

                            ))}

                        </ul>

                    </div>

                )}

                {weaknesses.length > 0 && (

                    <div>

                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Weaknesses
                        </p>

                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">

                            {weaknesses.map((item, i) => (

                                <li key={i}>
                                    {item}
                                </li>

                            ))}

                        </ul>

                    </div>

                )}

                {missingInformation.length > 0 && (
                    <div>
                        <p className="text-sm text-[var(--text-secondary)] mb-3">
                            Missing Information
                        </p>
                        <ul className="list-disc pl-5 space-y-2 text-[var(--text-primary)]">
                            {missingInformation.map((item, i) => (
                                <li key={i}>{item}</li>
                            ))}
                        </ul>
                    </div>
                )}

                {verdict && (
                    <p className="leading-7 text-[var(--text-primary)]">
                        {verdict}
                    </p>
                )}

            </div>

        </GlassCard>

    );

}

export default ReflectionCard;