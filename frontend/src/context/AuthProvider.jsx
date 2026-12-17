
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { AuthContext } from "./authContext";
import api, {
    getCurrentUser,
    loginWithGoogle,
    logoutUser,
} from "../services/api";

export default function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [status, setStatus] = useState("loading");
    const [busy, setBusy] = useState(false);

    const operationRef = useRef(0);
    const busyRef = useRef(false);

    const refreshSession = useCallback(async () => {
        const operation = ++operationRef.current;

        setStatus("loading");

        try {
            const response = await getCurrentUser();

            if (operation !== operationRef.current) return;

            setUser(response.data);
            setStatus("authenticated");
        } catch (error) {
            if (operation !== operationRef.current) return;

            setUser(null);

            if (error.response?.status === 401) {
                setStatus("guest");
            } else {
                setStatus("error");
            }
        }
    }, []);

    useEffect(() => {
        refreshSession();

        return () => {
            operationRef.current += 1;
        };
    }, [refreshSession]);

    const login = useCallback(async (idToken) => {
        if (busyRef.current || !idToken) return;

        busyRef.current = true;
        setBusy(true);

        const operation = ++operationRef.current;

        try {
            const response = await loginWithGoogle(idToken);

            if (operation !== operationRef.current) return;

            setUser(response.data);
            setStatus("authenticated");

            toast.success("Signed in successfully");
        } catch {
            if (operation !== operationRef.current) return;

            toast.error("Sign-in failed. Please try again.");
        } finally {
            busyRef.current = false;
            setBusy(false);
        }
    }, []);

    const logout = useCallback(async () => {
        if (busyRef.current) return;

        busyRef.current = true;
        setBusy(true);

        const operation = ++operationRef.current;

        try {
            await logoutUser();

            if (operation !== operationRef.current) return;

            window.google?.accounts?.id?.disableAutoSelect();

            try {
                sessionStorage.removeItem("ascent.research.v1");
            } catch (error) {
                console.warn("Unable to clear saved research from sessionStorage:", error);
            }

            setUser(null);
            setStatus("guest");

            toast.success("Signed out successfully");
        } catch {
            toast.error("Unable to sign out. Please try again.");
        } finally {
            busyRef.current = false;
            setBusy(false);
        }
    }, []);

    useEffect(() => {
        const interceptor = api.interceptors.response.use(
            (response) => response,
            (error) => {
                const url = error.config?.url ?? "";

                if (
                    error.response?.status === 401 &&
                    url.startsWith("/reports") &&
                    status === "authenticated" &&
                    !busyRef.current
                ) {
                    refreshSession();
                }

                return Promise.reject(error);
            }
        );

        return () => {
            api.interceptors.response.eject(interceptor);
        };
    }, [status, refreshSession]);

    return (
        <AuthContext.Provider
            value={{
                user,
                status,
                busy,
                login,
                logout,
                refreshSession,
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}