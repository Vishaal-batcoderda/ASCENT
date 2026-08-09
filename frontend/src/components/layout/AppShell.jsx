import { useState } from "react";
import { Outlet } from "react-router-dom";

import Sidebar from "./Sidebar";

function AppShell() {

    const [collapsed, setCollapsed] = useState(false);

    return (
        <div className="min-h-screen bg-[var(--bg)]">

            <Sidebar
                collapsed={collapsed}
                setCollapsed={setCollapsed}
            />

            <main
                className={`
                    min-h-screen
                    transition-[margin]
                    duration-300
                    ease-in-out
                    ${
                        collapsed
                            ? "ml-20"
                            : "ml-64"
                    }
                `}
            >

                <Outlet />

            </main>

        </div>
    );
}

export default AppShell;