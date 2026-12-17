import { useEffect, useRef, useState } from "react";
import { useAuth } from "../../context/authContext";

let googleScriptPromise = null;
let initialized = false;
let credentialHandler = null;

function loadGoogleScript() {
    if (window.google?.accounts?.id) {
        return Promise.resolve(window.google.accounts.id);
    }

    if (!googleScriptPromise) {
        googleScriptPromise = new Promise((resolve, reject) => {
            const script = document.createElement("script");
            script.src = "https://accounts.google.com/gsi/client";
            script.async = true;

            script.onload = () => {
                if (window.google?.accounts?.id) {
                    resolve(window.google.accounts.id);
                } else {
                    script.remove();
                    reject(new Error("Google Identity unavailable"));
                }
            };

            script.onerror = () => {
                script.remove();
                reject(new Error("Unable to load Google Identity"));
            };

            document.head.appendChild(script);
        }).catch((error) => {
            googleScriptPromise = null;
            throw error;
        });
    }

    return googleScriptPromise;
}

export default function GoogleSignIn({ collapsed = false }) {
    const standardRef = useRef(null);
    const iconRef = useRef(null);
    const [failed, setFailed] = useState(false);
    const [attempt, setAttempt] = useState(0);

    const { login, busy } = useAuth();

    useEffect(() => {
        credentialHandler = login;

        return () => {
            if (credentialHandler === login) {
                credentialHandler = null;
            }
        };
    }, [login]);

    useEffect(() => {
        let active = true;
        const standardContainer = standardRef.current;
        const iconContainer = iconRef.current;

        if (!standardContainer || !iconContainer) return;

        loadGoogleScript()
            .then((googleIdentity) => {
                if (!active) return;

                const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
                if (!clientId) {
                    throw new Error("Missing Google Client ID");
                }

                if (!initialized) {
                    googleIdentity.initialize({
                        client_id: clientId,
                        callback: (response) => {
                            if (response.credential) {
                                credentialHandler?.(response.credential);
                            }
                        },
                        ux_mode: "popup",
                        auto_select: false,
                    });

                    initialized = true;
                }

                // Clear before rendering to stay StrictMode-safe without duplicates.
                standardContainer.replaceChildren();
                iconContainer.replaceChildren();

                googleIdentity.renderButton(standardContainer, {
                    theme: "filled_black",
                    size: "large",
                    shape: "rectangular",
                    text: "signin_with",
                    type: "standard",
                    width: 216,
                });

                googleIdentity.renderButton(iconContainer, {
                    theme: "filled_black",
                    size: "large",
                    shape: "rectangular",
                    type: "icon",
                });
            })
            .catch(() => {
                if (active) setFailed(true);
            });

        return () => {
            active = false;
            standardContainer.replaceChildren();
            iconContainer.replaceChildren();
        };
    }, [attempt]);

    return (
        <div className="w-full">
            <div
                className={`flex h-[40px] w-full items-center transition-opacity duration-150 ${
                    collapsed ? "justify-center" : "justify-start"
                } ${busy || failed ? "pointer-events-none opacity-50" : ""}`}
            >
                <div
                    ref={standardRef}
                    className={
                        collapsed
                            ? "hidden"
                            : "flex h-[40px] w-full items-center overflow-hidden rounded"
                    }
                />
                <div
                    ref={iconRef}
                    className={
                        collapsed
                            ? "flex h-[40px] w-[40px] items-center justify-center overflow-hidden rounded"
                            : "hidden"
                    }
                />
            </div>

            {busy && !collapsed && (
                <p className="mt-2 text-xs text-[var(--text-muted)]">
                    Signing in...
                </p>
            )}

            {failed && (
                <button
                    type="button"
                    onClick={() => {
                        setFailed(false);
                        setAttempt((value) => value + 1);
                    }}
                    className="mt-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                >
                    Retry
                </button>
            )}
        </div>
    );
}