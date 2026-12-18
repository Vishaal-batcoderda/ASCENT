const SYMBOLS = {
    USD: "$",
    INR: "₹",
    EUR: "€",
    JPY: "¥",
    GBP: "£",
    CAD: "C$",
    AUD: "A$",
    HKD: "HK$",
};

function numberValue(value, decimals) {
    if (typeof value !== "number" || !Number.isFinite(value)) {
        return null;
    }

    if (Math.abs(value) < 0.5 * (10 ** -decimals)) {
        value = 0;
    }

    return new Intl.NumberFormat("en-US", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
    }).format(value);
}

function inferredDecimals(value) {
    const absolute = Math.abs(value);

    if (absolute === 0 || absolute >= 1) {
        return 2;
    }

    return Math.min(
        12,
        Math.max(2, Math.ceil(-Math.log10(absolute)) + 2)
    );
}

export function formatPlainNumber(value, decimals = 0) {
    return numberValue(value, decimals) ?? "—";
}

export function formatCurrency(value, currency, decimals = null) {
    if (decimals === null) {
        if (typeof value !== "number" || !Number.isFinite(value)) {
            return "—";
        }
        decimals = inferredDecimals(value);
    }

    const formatted = numberValue(value, decimals);
    if (formatted === null) return "—";

    if (currency === "GBp" || currency === "GBX" || currency === "ZAc") {
        return `${currency} ${formatted}`;
    }
    if (typeof currency !== "string" || !/^[A-Z]{3}$/.test(currency)) {
        return formatted;
    }

    const symbol = SYMBOLS[currency];
    return symbol ? `${symbol}${formatted}` : `${currency} ${formatted}`;
}
