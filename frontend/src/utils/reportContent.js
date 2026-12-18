import { formatCurrency, formatPlainNumber } from "./formatCurrency";

const isText = (value) => typeof value === "string" && value.trim().length > 0;
const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const isRecord = (value) => value !== null && typeof value === "object" && !Array.isArray(value);

export function validHistory(history) {
    if (!Array.isArray(history)) return [];

    return history.filter((item) => (
        isRecord(item)
        && isText(item.Date)
        && Number.isFinite(new Date(item.Date).getTime())
        && isNumber(item.Close)
    ));
}

export function hasMarketContent(market) {
    return isRecord(market) && (
        isText(market.company)
        || ["current_price", "market_cap", "volume", "high_52_week", "low_52_week"]
            .some((key) => isNumber(market[key]))
    );
}

export function hasTechnicalContent(technical) {
    if (!isRecord(technical)) return false;
    if (["sma", "ema", "rsi", "macd"].some((key) => isNumber(technical[key]))) {
        return true;
    }
    return isRecord(technical.bollinger)
        && ["upper", "middle", "lower"].some((key) => isNumber(technical.bollinger[key]));
}

export function hasRiskContent(risk) {
    return isRecord(risk) && (
        (isText(risk.level) && risk.level.trim() !== "Unknown")
        || isText(risk.summary)
        || (Array.isArray(risk.factors) && risk.factors.some(isText))
    );
}

export function hasReflectionContent(reflection) {
    return isRecord(reflection) && (
        isText(reflection.overall_quality)
        || isText(reflection.summary)
        || isText(reflection.verdict)
        || ["strengths", "weaknesses", "missing_information"].some(
            (key) => Array.isArray(reflection[key]) && reflection[key].some(isText),
        )
    );
}

export function hasPartialReportContent(report) {
    if (!isRecord(report)) return false;
    return hasMarketContent(report.market)
        || hasTechnicalContent(report.technical)
        || validHistory(report.history).length > 0
        || isText(report.news)
        || isText(report.analysis)
        || hasRiskContent(report.risk)
        || hasReflectionContent(report.reflection);
}

function addSection(lines, title, values) {
    const content = values.filter(Boolean);
    if (content.length) {
        lines.push(title, ...content, "");
    }
}

function textValue(value) {
    return isText(value) ? value.trim() : null;
}

export function buildReportCopyText(report) {
    const finalReport = typeof report?.report === "string" && report.report.trim()
        ? report.report
        : null;
    if (finalReport) return finalReport;
    if (!hasPartialReportContent(report)) return "";

    const ticker = textValue(report.ticker) || "Research";
    const company = textValue(report.company) || textValue(report.market?.company);
    const lines = [
        company ? `${company} (${ticker}) — Research` : `${ticker} — Research`,
    ];
    const query = textValue(report.query);
    if (query) {
        lines.push("", "Original research question", query);
    }

    const market = isRecord(report.market) ? report.market : {};
    const marketRows = [];
    if (isText(market.company)) marketRows.push(`Company: ${market.company.trim()}`);
    if (isNumber(market.current_price)) {
        marketRows.push(`Price: ${formatCurrency(market.current_price, market.currency)}`);
    }
    if (isNumber(market.high_52_week)) {
        marketRows.push(`52-week high: ${formatCurrency(market.high_52_week, market.currency)}`);
    }
    if (isNumber(market.low_52_week)) {
        marketRows.push(`52-week low: ${formatCurrency(market.low_52_week, market.currency)}`);
    }
    if (isNumber(market.volume)) {
        marketRows.push(`Trading volume: ${formatPlainNumber(market.volume, 0)}`);
    }
    if (isNumber(market.market_cap)) {
        const value = market.market_cap_currency
            ? formatCurrency(market.market_cap, market.market_cap_currency, 0)
            : `${formatPlainNumber(market.market_cap, 0)} (currency unavailable)`;
        marketRows.push(`Market capitalization: ${value}`);
    }
    addSection(lines, "Market Summary", marketRows);

    const technical = isRecord(report.technical) ? report.technical : {};
    const technicalRows = [];
    for (const [key, label] of [
        ["sma", "SMA"],
        ["ema", "EMA"],
        ["macd", "MACD"],
    ]) {
        if (isNumber(technical[key])) {
            technicalRows.push(`${label}: ${formatCurrency(technical[key], market.currency, 2)}`);
        }
    }
    if (isNumber(technical.rsi)) {
        technicalRows.push(`RSI: ${formatPlainNumber(technical.rsi, 2)}`);
    }
    if (isRecord(technical.bollinger)) {
        for (const [key, label] of [
            ["upper", "Bollinger upper band"],
            ["middle", "Bollinger middle band"],
            ["lower", "Bollinger lower band"],
        ]) {
            if (isNumber(technical.bollinger[key])) {
                technicalRows.push(
                    `${label}: ${formatCurrency(technical.bollinger[key], market.currency, 2)}`,
                );
            }
        }
    }
    addSection(lines, "Technical Analysis", technicalRows);

    const history = validHistory(report.history);
    const latest = history[history.length - 1];
    if (latest) {
        addSection(lines, "Price History", [
            `Latest closing price (${new Date(latest.Date).toLocaleDateString("en-US")}): `
                + formatCurrency(latest.Close, market.currency),
        ]);
    }

    addSection(lines, "News Summary", [textValue(report.news)]);
    addSection(lines, "Preliminary Analysis", [textValue(report.analysis)]);

    const risk = isRecord(report.risk) ? report.risk : {};
    const riskRows = [];
    if (isText(risk.level) && risk.level.trim() !== "Unknown") {
        riskRows.push(`Risk level: ${risk.level.trim()}`);
        if (isNumber(risk.confidence) && risk.confidence >= 0 && risk.confidence <= 100) {
            riskRows.push(`Confidence: ${formatPlainNumber(risk.confidence, 0)}%`);
        }
    }
    if (isText(risk.summary)) riskRows.push(risk.summary.trim());
    if (Array.isArray(risk.factors)) {
        riskRows.push(...risk.factors.filter(isText).map((factor) => `- ${factor.trim()}`));
    }
    addSection(lines, "Risk Assessment", riskRows);

    const reflection = isRecord(report.reflection) ? report.reflection : {};
    const reflectionRows = [];
    if (isText(reflection.overall_quality) && reflection.overall_quality.trim() !== "Unknown") {
        reflectionRows.push(`Overall quality: ${reflection.overall_quality.trim()}`);
        if (
            isNumber(reflection.confidence)
            && reflection.confidence >= 0
            && reflection.confidence <= 100
        ) {
            reflectionRows.push(`Confidence: ${formatPlainNumber(reflection.confidence, 0)}%`);
        }
    }
    if (isText(reflection.summary)) reflectionRows.push(reflection.summary.trim());
    for (const [key, label] of [
        ["strengths", "Strengths"],
        ["weaknesses", "Weaknesses"],
        ["missing_information", "Missing information"],
    ]) {
        if (Array.isArray(reflection[key])) {
            const items = reflection[key].filter(isText).map((item) => `- ${item.trim()}`);
            if (items.length) reflectionRows.push(`${label}:`, ...items);
        }
    }
    if (isText(reflection.verdict)) reflectionRows.push(reflection.verdict.trim());
    addSection(lines, "Reflection", reflectionRows);

    return lines.join("\n").trim();
}
