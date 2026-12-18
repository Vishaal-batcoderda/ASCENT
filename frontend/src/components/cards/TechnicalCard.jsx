import GlassCard from "../ui/GlassCard";
import { formatCurrency, formatPlainNumber } from "../../utils/formatCurrency";

function TechnicalCard({ technical, currency }) {
    if (!technical || typeof technical !== "object") return null;

    const rows = [];
    for (const [key, label] of [
        ["sma", "SMA (20)"],
        ["ema", "EMA (20)"],
        ["rsi", "RSI (14)"],
        ["macd", "MACD"],
    ]) {
        const value = technical[key];
        if (typeof value !== "number" || !Number.isFinite(value)) continue;
        rows.push([
            label,
            key === "rsi"
                ? formatPlainNumber(value, 2)
                : formatCurrency(value, currency, 2),
        ]);
    }

    if (technical.bollinger && typeof technical.bollinger === "object") {
        const bandValues = ["upper", "middle", "lower"]
            .filter((key) => (
                typeof technical.bollinger[key] === "number"
                && Number.isFinite(technical.bollinger[key])
            ))
            .map((key) => formatCurrency(technical.bollinger[key], currency, 2));
        if (bandValues.length) rows.push(["Bollinger Bands", bandValues.join(" / ")]);
    }
    if (rows.length === 0) return null;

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
                            className={`text-right ${
                                label === "RSI (14)" &&
                                technical.rsi >= 50 &&
                                technical.rsi < 70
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

export default TechnicalCard;