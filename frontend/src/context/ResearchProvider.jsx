import {
    useCallback,
    useEffect,
    useMemo,
    useRef,
    useState,
} from "react";
import { toast } from "sonner";

import { useAuth } from "./authContext";
import { ResearchContext } from "./researchContext";
import { saveReport } from "../services/api";

const STORAGE_KEY = "ascent.research.v1";
const SAVE_STATUSES = new Set([
    "not-saved",
    "saving",
    "saved",
    "failed",
    "deleted",
]);

function researchError(code, retryAfter) {
    const messages = {
        research_rate_limited: {
            title: "Please wait before researching again",
            message: `Research is limited to a few submissions per minute. Try again${retryAfter ? ` in ${retryAfter} seconds` : " shortly"}.`,
        },
        research_capacity_busy: {
            title: "Research is busy",
            message: "Another analysis is running. Please try again shortly.",
        },
        provider_rate_limited: {
            title: "AI provider is temporarily at capacity",
            message: "The provider's current quota is temporarily exhausted. Please try again later.",
        },
    };
    const knownError = messages[code];
    if (knownError) {
        return Object.assign(new Error(knownError.message), {
            title: knownError.title,
            code,
        });
    }

    return Object.assign(new Error("Analysis failed. Please try again."), {
        title: "Analysis failed",
        code: code || "analysis_failed",
    });
}

async function getRequestError(response) {
    let payload = null;
    try {
        payload = await response.json();
    } catch {
        // Use the status-based fallback when the response is not JSON.
    }

    const detail = payload?.detail;
    const code = typeof detail === "object" ? detail.code : null;
    const retryAfter = response.headers.get("Retry-After");

    if (code) {
        return researchError(code, retryAfter);
    }
    if (response.status === 429) {
        return researchError("research_rate_limited", retryAfter);
    }
    if (response.status === 503) {
        return researchError("research_capacity_busy");
    }
    return Object.assign(
        new Error(typeof detail === "string" ? detail : `Analysis request failed (HTTP ${response.status}).`),
        { title: "Analysis failed", code: "analysis_failed" }
    );
}

function createEmptyResearch() {
    return {
        ticker: "",
        query: "",
        loading: false,
        error: null,
        timelineProgress: 0,
        executionPlan: [],
        analysisComplete: false,
        researchId: null,
        market: null,
        technical: null,
        history: [],
        news: "",
        analysis: "",
        risk: null,
        reflection: null,
        report: "",
        reportId: null,
        saveStatus: "not-saved",
        userId: null,
    };
}

function getSnapshot(research) {
    const {
        ticker,
        query,
        timelineProgress,
        executionPlan,
        analysisComplete,
        researchId,
        market,
        technical,
        history,
        news,
        analysis,
        risk,
        reflection,
        report,
        reportId,
        saveStatus,
        userId,
    } = research;

    return {
        ticker,
        query,
        timelineProgress,
        executionPlan,
        analysisComplete,
        researchId,
        market,
        technical,
        history,
        news,
        analysis,
        risk,
        reflection,
        report,
        reportId,
        saveStatus,
        userId,
    };
}

function isValidSnapshot(value) {
    return Boolean(
        value &&
        typeof value === "object" &&
        value.analysisComplete === true &&
        typeof value.ticker === "string" &&
        typeof value.query === "string" &&
        typeof value.researchId === "string" &&
        value.researchId.trim() &&
        typeof value.timelineProgress === "number" &&
        Array.isArray(value.executionPlan) &&
        Array.isArray(value.history) &&
        (value.market === null || (typeof value.market === "object" && !Array.isArray(value.market))) &&
        (value.technical === null || (typeof value.technical === "object" && !Array.isArray(value.technical))) &&
        typeof value.news === "string" &&
        typeof value.analysis === "string" &&
        (value.risk === null || (typeof value.risk === "object" && !Array.isArray(value.risk))) &&
        (value.reflection === null || (typeof value.reflection === "object" && !Array.isArray(value.reflection))) &&
        typeof value.report === "string" &&
        (value.reportId === null || typeof value.reportId === "string") &&
        (value.userId === null || typeof value.userId === "string")
    );
}

function safelyRemoveSnapshot() {
    try {
        sessionStorage.removeItem(STORAGE_KEY);
    } catch (error) {
        console.warn("Unable to clear saved research from sessionStorage:", error);
    }
}

export default function ResearchProvider({ children }) {
    const { user, status: authStatus } = useAuth();
    const userId = user?.id ?? null;
    const [research, setResearch] = useState(createEmptyResearch);
    const researchRef = useRef(research);
    const authRef = useRef({ status: authStatus, userId });
    const activeRunRef = useRef(null);
    const runSequenceRef = useRef(0);
    const authResolvedRef = useRef(false);
    const previousUserIdRef = useRef(null);
    const pendingAutoSaveRef = useRef(null);
    const attemptedSavesRef = useRef(new Set());
    const inFlightSavesRef = useRef(new Set());

    authRef.current = { status: authStatus, userId };

    const updateResearch = useCallback((nextOrUpdater) => {
        const next = typeof nextOrUpdater === "function"
            ? nextOrUpdater(researchRef.current)
            : nextOrUpdater;
        researchRef.current = next;
        setResearch(next);
        return next;
    }, []);

    const stopActiveRun = useCallback(() => {
        const activeRun = activeRunRef.current;
        if (!activeRun) return;

        activeRunRef.current = null;
        activeRun.controller.abort();
    }, []);

    const clearResearch = useCallback(() => {
        stopActiveRun();
        pendingAutoSaveRef.current = null;
        updateResearch(createEmptyResearch());
        safelyRemoveSnapshot();
    }, [stopActiveRun, updateResearch]);

    const saveCompletedResearch = useCallback(async (
        snapshot,
        targetUserId,
        { retry = false } = {}
    ) => {
        const currentAuth = authRef.current;

        if (
            !targetUserId ||
            currentAuth.status !== "authenticated" ||
            currentAuth.userId !== targetUserId ||
            !snapshot.researchId ||
            snapshot.saveStatus === "deleted" ||
            (snapshot.userId && snapshot.userId !== targetUserId)
        ) {
            return false;
        }

        const saveKey = `${targetUserId}:${snapshot.researchId}`;
        if (inFlightSavesRef.current.has(saveKey)) return false;
        if (!retry && attemptedSavesRef.current.has(saveKey)) return false;

        attemptedSavesRef.current.add(saveKey);
        inFlightSavesRef.current.add(saveKey);

        const boundSnapshot = { ...snapshot, userId: targetUserId };
        if (researchRef.current.researchId === snapshot.researchId) {
            updateResearch((current) => ({
                ...current,
                userId: targetUserId,
                saveStatus: "saving",
            }));
        }

        try {
            const response = await saveReport({
                research_id: boundSnapshot.researchId,
                ticker: boundSnapshot.ticker,
                company: boundSnapshot.market?.company ?? null,
                query: boundSnapshot.query,
                market: boundSnapshot.market,
                technical: boundSnapshot.technical,
                history: boundSnapshot.history,
                news: boundSnapshot.news,
                analysis: boundSnapshot.analysis,
                risk: boundSnapshot.risk,
                reflection: boundSnapshot.reflection,
                report: boundSnapshot.report,
            });
            const savedReportId = response.data?.id;
            if (typeof savedReportId !== "string" || !savedReportId) {
                throw new Error("The save response did not include a report ID.");
            }

            if (
                authRef.current.status === "authenticated" &&
                authRef.current.userId === targetUserId &&
                researchRef.current.researchId === snapshot.researchId &&
                researchRef.current.userId === targetUserId
            ) {
                updateResearch((current) => ({
                    ...current,
                    reportId: savedReportId,
                    saveStatus: "saved",
                }));
            }
            return true;
        } catch (error) {
            console.error("ASCENT report save error:", error);

            if (
                authRef.current.status === "authenticated" &&
                authRef.current.userId === targetUserId &&
                researchRef.current.researchId === snapshot.researchId &&
                researchRef.current.userId === targetUserId
            ) {
                updateResearch((current) => ({
                    ...current,
                    reportId: null,
                    saveStatus: "failed",
                }));
                toast.error("Research completed, but the report could not be saved.", {
                    description: error.response?.data?.detail || error.message,
                });
            }
            return false;
        } finally {
            inFlightSavesRef.current.delete(saveKey);
        }
    }, [updateResearch]);

    const bindAndSaveGuestResearch = useCallback((targetUserId) => {
        const current = researchRef.current;

        if (
            !targetUserId ||
            !current.analysisComplete ||
            (current.userId && current.userId !== targetUserId) ||
            current.saveStatus === "deleted" ||
            current.saveStatus === "saved" ||
            current.saveStatus === "saving"
        ) {
            return;
        }

        const boundSnapshot = { ...current, userId: targetUserId };
        updateResearch(boundSnapshot);

        if (current.saveStatus === "not-saved") {
            void saveCompletedResearch(boundSnapshot, targetUserId);
        }
    }, [saveCompletedResearch, updateResearch]);

    const setTicker = useCallback((ticker) => {
        updateResearch((current) => ({ ...current, ticker }));
    }, [updateResearch]);

    const setQuery = useCallback((query) => {
        updateResearch((current) => ({ ...current, query }));
    }, [updateResearch]);

    const startResearch = useCallback(async () => {
        const current = researchRef.current;
        const ticker = current.ticker.trim().toUpperCase();
        const query = current.query.trim();

        if (!ticker || !query || activeRunRef.current) return false;

        const runId = `${Date.now()}-${++runSequenceRef.current}`;
        const controller = new AbortController();
        const ownerId = authRef.current.userId;
        activeRunRef.current = { runId, controller, ownerId };
        pendingAutoSaveRef.current = null;

        updateResearch({
            ...createEmptyResearch(),
            ticker,
            query,
            loading: true,
        });

        let completeSeen = false;
        const isCurrentRun = () => activeRunRef.current?.runId === runId;

        try {
            const response = await fetch("/api/stock/analyze/stream", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ ticker, query }),
                signal: controller.signal,
            });

            if (!response.ok || !response.body) {
                throw await getRequestError(response);
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;
                if (!isCurrentRun()) return false;

                buffer += decoder.decode(value, { stream: true });
                const parts = buffer.split("\n\n");
                buffer = parts.pop();
                const messages = parts.filter((message) => message.startsWith("data: "));

                for (const message of messages) {
                    if (!isCurrentRun() || completeSeen) continue;

                    const event = JSON.parse(message.replace("data: ", ""));
                    if (event.type === "plan") {
                        updateResearch((currentResearch) => ({
                            ...currentResearch,
                            executionPlan: event.agents,
                        }));
                    } else if (event.type === "progress") {
                        updateResearch((currentResearch) => ({
                            ...currentResearch,
                            timelineProgress: event.completed,
                        }));
                    } else if (event.type === "complete") {
                        const result = event.result;
                        if (
                            !result ||
                            typeof result.research_id !== "string" ||
                            !result.research_id.trim()
                        ) {
                            throw new Error("Research completed without a valid research ID.");
                        }

                        completeSeen = true;
                        const completedResearch = {
                            ...researchRef.current,
                            loading: true,
                            error: null,
                            analysisComplete: true,
                            researchId: result.research_id,
                            market: result.market ?? null,
                            technical: result.technical ?? null,
                            history: result.history ?? [],
                            news: result.news ?? "",
                            analysis: result.analysis ?? "",
                            risk: result.risk ?? null,
                            reflection: result.reflection ?? null,
                            report: result.report ?? "",
                            reportId: null,
                            saveStatus: "not-saved",
                            userId: ownerId,
                        };
                        updateResearch(completedResearch);

                        const currentAuth = authRef.current;
                        if (
                            currentAuth.status === "authenticated" &&
                            (!ownerId || ownerId === currentAuth.userId)
                        ) {
                            const targetUserId = ownerId || currentAuth.userId;
                            const boundSnapshot = {
                                ...completedResearch,
                                userId: targetUserId,
                            };
                            updateResearch(boundSnapshot);
                            void saveCompletedResearch(boundSnapshot, targetUserId);
                        } else if (currentAuth.status === "loading") {
                            pendingAutoSaveRef.current = {
                                runId,
                                researchId: result.research_id,
                            };
                        }
                    } else if (event.type === "error") {
                        throw researchError(event.code, event.retry_after);
                    }
                }
            }

            if (!isCurrentRun()) return false;
            if (!completeSeen) {
                throw new Error("The research stream ended before completion.");
            }
            return true;
        } catch (error) {
            if (!isCurrentRun() || error.name === "AbortError") return false;

            controller.abort();
            console.error("ASCENT analysis error:", error);
            updateResearch((currentResearch) => ({
                ...currentResearch,
                error: error.message || "Something went wrong during analysis.",
            }));
            toast.error(error.title || "Analysis failed", {
                description: error instanceof TypeError
                    ? "Unable to connect to ASCENT."
                    : error.message || "Something went wrong during analysis.",
            });
            return false;
        } finally {
            if (isCurrentRun()) {
                activeRunRef.current = null;
                updateResearch((currentResearch) => ({
                    ...currentResearch,
                    loading: false,
                }));
            }
        }
    }, [saveCompletedResearch, updateResearch]);

    const retrySave = useCallback(() => {
        const current = researchRef.current;
        const targetUserId = authRef.current.userId;

        if (
            authRef.current.status !== "authenticated" ||
            !targetUserId ||
            !current.analysisComplete ||
            current.saveStatus !== "failed" ||
            (current.userId && current.userId !== targetUserId)
        ) {
            return Promise.resolve(false);
        }

        const boundSnapshot = { ...current, userId: targetUserId };
        updateResearch(boundSnapshot);
        return saveCompletedResearch(boundSnapshot, targetUserId, { retry: true });
    }, [saveCompletedResearch, updateResearch]);

    const clearReportReference = useCallback((deletedReportId) => {
        const current = researchRef.current;
        if (
            !current.reportId ||
            (deletedReportId && current.reportId !== deletedReportId)
        ) {
            return;
        }

        updateResearch((value) => ({
            ...value,
            reportId: null,
            saveStatus: "deleted",
        }));
    }, [updateResearch]);

    useEffect(() => {
        if (authStatus !== "guest" && authStatus !== "authenticated") return;

        const firstResolution = !authResolvedRef.current;
        const previousUserId = previousUserIdRef.current;
        const hasLiveResearch = Boolean(
            activeRunRef.current || researchRef.current.analysisComplete
        );

        authResolvedRef.current = true;
        previousUserIdRef.current = userId;

        if (firstResolution) {
            if (!hasLiveResearch) {
                let rawSnapshot;
                try {
                    rawSnapshot = sessionStorage.getItem(STORAGE_KEY);
                } catch (error) {
                    console.warn("Unable to read saved research from sessionStorage:", error);
                    return;
                }

                if (!rawSnapshot) return;

                try {
                    const stored = JSON.parse(rawSnapshot);
                    if (!isValidSnapshot(stored)) {
                        safelyRemoveSnapshot();
                        return;
                    }

                    const storedUserId = stored.userId ?? null;
                    if (
                        (storedUserId && storedUserId !== userId) ||
                        (storedUserId && authStatus !== "authenticated")
                    ) {
                        safelyRemoveSnapshot();
                        return;
                    }

                    const restored = {
                        ...createEmptyResearch(),
                        ...stored,
                        loading: false,
                        error: null,
                        saveStatus: stored.saveStatus === "saving"
                            ? "failed"
                            : SAVE_STATUSES.has(stored.saveStatus)
                                ? stored.saveStatus
                                : "not-saved",
                    };
                    if (restored.saveStatus === "saved" && !restored.reportId) {
                        restored.saveStatus = "failed";
                    }
                    updateResearch(restored);

                    if (authStatus === "authenticated" && !storedUserId) {
                        bindAndSaveGuestResearch(userId);
                    }
                } catch (error) {
                    console.warn("Unable to restore saved research:", error);
                    safelyRemoveSnapshot();
                }
            } else if (
                authStatus === "authenticated" &&
                researchRef.current.analysisComplete &&
                !researchRef.current.userId
            ) {
                bindAndSaveGuestResearch(userId);
            }

            const pendingSave = pendingAutoSaveRef.current;
            if (
                pendingSave &&
                authStatus === "authenticated" &&
                researchRef.current.researchId === pendingSave.researchId
            ) {
                pendingAutoSaveRef.current = null;
                bindAndSaveGuestResearch(userId);
            }
            return;
        }

        if (previousUserId !== userId && previousUserId !== null) {
            pendingAutoSaveRef.current = null;
            clearResearch();
            return;
        }

        if (previousUserId === null && userId !== null) {
            bindAndSaveGuestResearch(userId);
        }

        const pendingSave = pendingAutoSaveRef.current;
        if (
            pendingSave &&
            authStatus === "authenticated" &&
            researchRef.current.researchId === pendingSave.researchId
        ) {
            pendingAutoSaveRef.current = null;
            bindAndSaveGuestResearch(userId);
        } else if (pendingSave && authStatus === "guest") {
            pendingAutoSaveRef.current = null;
        }
    }, [
        authStatus,
        bindAndSaveGuestResearch,
        clearResearch,
        updateResearch,
        userId,
    ]);

    useEffect(() => {
        if (!authResolvedRef.current || !research.analysisComplete) return;

        try {
            sessionStorage.setItem(STORAGE_KEY, JSON.stringify(getSnapshot(research)));
        } catch (error) {
            console.warn("Unable to persist completed research to sessionStorage:", error);
        }
    }, [research]);

    useEffect(() => () => {
        stopActiveRun();
    }, [stopActiveRun]);

    const canSaveReport = Boolean(
        authStatus === "authenticated" &&
        research.analysisComplete &&
        research.saveStatus !== "saved" &&
        research.saveStatus !== "saving" &&
        research.saveStatus !== "deleted" &&
        (!research.userId || research.userId === userId)
    );

    const value = useMemo(() => ({
        ...research,
        canSaveReport,
        setTicker,
        setQuery,
        startResearch,
        clearResearch,
        retrySave,
        clearReportReference,
    }), [
        research,
        canSaveReport,
        setTicker,
        setQuery,
        startResearch,
        clearResearch,
        retrySave,
        clearReportReference,
    ]);

    return (
        <ResearchContext.Provider value={value}>
            {children}
        </ResearchContext.Provider>
    );
}
