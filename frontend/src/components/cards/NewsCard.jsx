import ReactMarkdown from "react-markdown";
import GlassCard from "../ui/GlassCard";

function NewsCard({ news }) {

    return (

        <GlassCard>

            <div className="mb-7">

                <p className="section-label">
                    CONTEXT
                </p>

                <h2 className="card-title mt-2">
                    News & Market Context
                </h2>

            </div>

            {

                news ? (

                    <article
                        className="
                            max-w-none
                            leading-8
                            text-[var(--text-primary)]
                        "
                    >

                        <ReactMarkdown>

                            {news}

                        </ReactMarkdown>

                    </article>

                ) : (

                    <p className="card-description">
                        Analyze a stock to view the latest news summary.
                    </p>

                )

            }

        </GlassCard>

    );

}

export default NewsCard;