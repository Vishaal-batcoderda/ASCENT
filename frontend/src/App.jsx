import {
    BrowserRouter,
    Navigate,
    Route,
    Routes,
} from "react-router-dom";

import AppShell from "./components/layout/AppShell";
import Dashboard from "./pages/Dashboard";

function PlaceholderPage({ title }) {

    return (
        <div className="min-h-screen px-8 py-10">

            <p className="section-label">
                ASCENT
            </p>

            <h1 className="page-title mt-2">
                {title}
            </h1>

            <p className="page-subtitle mt-2">
                This section is coming next.
            </p>

        </div>
    );
}

function App() {

    return (
        <BrowserRouter>

            <Routes>

                <Route element={<AppShell />}>

                    <Route
                        path="/research"
                        element={<Dashboard />}
                    />

                    <Route
                        path="/reports"
                        element={
                            <PlaceholderPage title="Reports" />
                        }
                    />

                    <Route
                        path="/methodology"
                        element={
                            <PlaceholderPage title="Methodology" />
                        }
                    />

                    <Route
                        path="/about"
                        element={
                            <PlaceholderPage title="About" />
                        }
                    />

                    <Route
                        path="/"
                        element={
                            <Navigate
                                to="/research"
                                replace
                            />
                        }
                    />

                </Route>

            </Routes>

        </BrowserRouter>
    );
}

export default App;