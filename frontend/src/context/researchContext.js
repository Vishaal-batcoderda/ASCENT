import { createContext, useContext } from "react";

export const ResearchContext = createContext(null);

export function useResearch() {
    const context = useContext(ResearchContext);

    if (!context) {
        throw new Error("useResearch must be used within ResearchProvider");
    }

    return context;
}
