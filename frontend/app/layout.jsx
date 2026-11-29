
import Header from "../components/Header.jsx";

import "../css/reset.css";
import "../css/layout.css";
import "../css/cards.css";
import "../css/responsive.css";

export const metadata = {
    title: "Hospital Infection Dashboard",
    description: "Hospital Infection Analysis"
};

export default function RootLayout({ children }) {
    return (
        <html lang="en">
            <body>
                <Header />

                <main>
                    {children}
                </main>
            </body>
        </html>
    );
}
