import GlassCard from "../ui/GlassCard";

function MarketCard({ market }) {
    return (
        <GlassCard>

            <div className="mb-7">

                <p className="text-xs uppercase tracking-[0.2em] text-[var(--judgment)]">
                    FACTS
                </p>

                <h2 className="card-title mt-2">
                    Market Overview
                </h2>

            </div>

            {market ? (

                <div className="space-y-4">

                    <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                        <span className="text-[var(--text-secondary)]">
                            Company
                        </span>

                        <span className="font-medium text-[var(--text-primary)]">
                            {market.company}
                        </span>

                    </div>

                    <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                        <span className="text-[var(--text-secondary)]">
                            Price
                        </span>

                        <span className="font-semibold text-[var(--success)]">
                            ${market.current_price}
                        </span>

                    </div>

                    <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                        <span className="text-[var(--text-secondary)]">
                            Volume
                        </span>

                        <span className="text-[var(--text-primary)]">
                            {market.volume.toLocaleString()}
                        </span>

                    </div>

                    <div className="flex justify-between items-center border-b border-[var(--border)] pb-3">

                        <span className="text-[var(--text-secondary)]">
                            52W High
                        </span>

                        <span className="text-[var(--text-primary)]">
                            ${market.high_52_week}
                        </span>

                    </div>

                    <div className="flex justify-between items-center">

                        <span className="text-[var(--text-secondary)]">
                            52W Low
                        </span>

                        <span className="text-[var(--text-primary)]">
                            ${market.low_52_week}
                        </span>

                    </div>

                </div>

            ) : (

                <p className="card-description">
                    Analyze a stock to view market data.
                </p>

            )}

        </GlassCard>
    );
}

export default MarketCard;