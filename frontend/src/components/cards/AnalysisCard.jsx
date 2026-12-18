import GlassCard from "../ui/GlassCard";
import MarkdownContent from "../ui/MarkdownContent";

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

            <MarkdownContent>
                {analysis}
            </MarkdownContent>

        </GlassCard>

    );

}

export default AnalysisCard;