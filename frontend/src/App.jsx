import {
    BrowserRouter,
    Navigate,
    Route,
    Routes,
} from "react-router-dom";
import { Toaster } from "sonner";
import AppShell from "./components/layout/AppShell";
import Dashboard from "./pages/Dashboard";
import Reports from "./pages/Reports";
import ReportDetail from "./pages/ReportDetail";
import Methodology from "./pages/Methodology";
import About from "./pages/About";
import AuthProvider from "./context/AuthProvider";
import ResearchProvider from "./context/ResearchProvider";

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
            <AuthProvider>
                <ResearchProvider>
                    <Toaster
                        position="top-right"
                        richColors
                        closeButton
                        duration={5000}
                    />
                    <Routes>

                    <Route element={<AppShell />}>

                        <Route
                            path="/research"
                            element={<Dashboard />}
                        />

                        <Route
                            path="/reports/:id"
                            element={<ReportDetail />}
                        />

                        <Route
                            path="/reports"
                            element={<Reports />}
                        />

                        <Route
                            path="/methodology"
                            element={<Methodology />}
                        />

                        <Route
                            path="/about"
                            element={<About />}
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
                </ResearchProvider>
            </AuthProvider>
        </BrowserRouter>
    );
}

export default App;