import { useState } from "react";

import Header from "./components/Header.jsx";

import DashboardPage from "./pages/DashboardPage.jsx";
import MapPage from "./pages/MapPage.jsx";

export default function App() {

    const [page, setPage] = useState("bi");

    return (
        <>
            <Header page={page} setPage={setPage} />

            <main>

                {page === "bi" && <DashboardPage />}

                {page === "map" && <MapPage />}

            </main>
        </>
    );
}