import GlassCard from "../ui/GlassCard";
import { formatCurrency, formatPlainNumber } from "../../utils/formatCurrency";

function MarketCard({ market }) {
    if (!market || typeof market !== "object") return null;

    const rows = [];
    if (typeof market.company === "string" && market.company.trim()) {
        rows.push(["Company", market.company]);
    }
    if (typeof market.current_price === "number" && Number.isFinite(market.current_price)) {
        rows.push(["Price", formatCurrency(market.current_price, market.currency)]);
    }
    if (typeof market.volume === "number" && Number.isFinite(market.volume)) {
        rows.push(["Volume", formatPlainNumber(market.volume)]);
    }
    if (typeof market.high_52_week === "number" && Number.isFinite(market.high_52_week)) {
        rows.push(["52W High", formatCurrency(market.high_52_week, market.currency)]);
    }
    if (typeof market.market_cap === "number" && Number.isFinite(market.market_cap)) {
        const value = market.market_cap_currency
            ? formatCurrency(market.market_cap, market.market_cap_currency, 0)
            : `${formatPlainNumber(market.market_cap, 0)} (currency unavailable)`;
        rows.push(["Market Cap", value]);
    }
    if (typeof market.low_52_week === "number" && Number.isFinite(market.low_52_week)) {
        rows.push(["52W Low", formatCurrency(market.low_52_week, market.currency)]);
    }
    if (rows.length === 0) return null;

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

            <div className="space-y-4">
                {rows.map(([label, value], index) => (
                    <div
                        key={label}
                        className={`flex justify-between items-center gap-4 ${index < rows.length - 1 ? "border-b border-[var(--border)] pb-3" : ""}`}
                    >
                        <span className="text-[var(--text-secondary)]">
                            {label}
                        </span>
                        <span
                            className={`text-right font-medium ${
                                label === "Price"
                                    ? "font-semibold text-(--success)"
                                    : "text-(--text-primary)"
                            }`}
                        >
                            {value}
                        </span>
                    </div>
                ))}
            </div>

        </GlassCard>
    );
}

export default MarketCard;