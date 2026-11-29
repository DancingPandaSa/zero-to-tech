import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

// Global CSS
import "./css/reset.css";
import "./css/layout.css";
import "./css/cards.css";

import App from "./App.jsx";

import "./css/responsive.css";

createRoot(document.getElementById("root")).render(
    <BrowserRouter>
        <App />
    </BrowserRouter>
);