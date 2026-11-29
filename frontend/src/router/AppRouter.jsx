
import { Routes, Route, Navigate } from "react-router-dom";

import DashboardPage from "../pages/DashboardPage.jsx";
import MapPage from "../pages/MapPage.jsx";

export default function AppRouter() {
    return (
        <Routes>

            <Route
                path="/"
                element={<Navigate to="/dashboard" replace />}
            />

            <Route
                path="/dashboard"
                element={<DashboardPage />}
            />

            <Route
                path="/map"
                element={<MapPage />}
            />

            <Route
                path="*"
                element={<h2>404 - Page Not Found</h2>}
            />

        </Routes>
    );
}
