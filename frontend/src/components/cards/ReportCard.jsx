import ReactMarkdown from "react-markdown";
import GlassCard from "../ui/GlassCard";

function ReportCard({ report }) {

    return (

        <GlassCard>

            <div className="mb-7">

                <p className="section-label">
                    VERDICT
                </p>

                <h2 className="card-title mt-2">
                    Investment Report
                </h2>

            </div>

            {

                report ? (

                    <article
                        className="
                            max-w-none
                            leading-8
                            text-[var(--text-primary)]
                        "
                    >

                        <ReactMarkdown>

                            {report}

                        </ReactMarkdown>

                    </article>

                ) : (

                    <p className="card-description">
                        Analyze a stock to generate an AI report.
                    </p>

                )

            }

        </GlassCard>

    );

}

export default ReportCard;