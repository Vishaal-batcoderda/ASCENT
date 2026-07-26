import GlassCard from "../ui/GlassCard";

function TechnicalCard({ technical }) {

    return (

        <GlassCard>

            <div className="mb-7">

                <p className="section-label">
                    FACTS
                </p>

                <h2 className="card-title mt-2">
                    Technical Indicators
                </h2>

            </div>

            {
                technical ? (

                    <div className="space-y-4">

                        <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                            <span className="text-[var(--text-secondary)]">
                                SMA (20)
                            </span>

                            <span className="text-[var(--text-primary)]">
                                {technical.sma}
                            </span>

                        </div>

                        <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                            <span className="text-[var(--text-secondary)]">
                                EMA (20)
                            </span>

                            <span className="text-[var(--text-primary)]">
                                {technical.ema}
                            </span>

                        </div>

                        <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                            <span className="text-[var(--text-secondary)]">
                                RSI (14)
                            </span>

                            <span className="font-semibold text-[var(--success)]">
                                {technical.rsi}
                            </span>

                        </div>

                        <div className="flex justify-between items-center">

                            <span className="text-[var(--text-secondary)]">
                                MACD
                            </span>

                            <span className="text-[var(--text-primary)]">
                                {technical.macd}
                            </span>

                        </div>

                    </div>

                ) : (

                    <p className="card-description">
                        Analyze a stock to view technical indicators.
                    </p>

                )
            }

        </GlassCard>

    );

}

export default TechnicalCard;