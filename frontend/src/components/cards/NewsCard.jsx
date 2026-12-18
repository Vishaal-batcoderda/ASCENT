import GlassCard from "../ui/GlassCard";
import MarkdownContent from "../ui/MarkdownContent";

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

                    <MarkdownContent>
                        {news}
                    </MarkdownContent>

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