import ReactMarkdown from "react-markdown";
import GlassCard from "../ui/GlassCard";

function AnalysisCard({ analysis }) {

    if (!analysis) return null;

    return (

        <GlassCard>

            <div className="mb-7">

                <p className="section-label">
                    JUDGMENT
                </p>

                <h2 className="card-title mt-2">
                    AI Analysis
                </h2>

            </div>

            <article
                className="
                    max-w-none
                    leading-8
                    text-[var(--text-primary)]
                "
            >

                <ReactMarkdown>

                    {analysis}

                </ReactMarkdown>

            </article>

        </GlassCard>

    );

}

export default AnalysisCard;