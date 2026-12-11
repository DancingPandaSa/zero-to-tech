import Header from "../components/Header.jsx";
import { siteData } from "../data/siteData.js";

import "../css/reset.css";
import "../css/tokens.css";
import "../css/cartoon.css";
import "../css/scientific.css";
import "../css/layout.css";
import "../css/responsive.css";

export const metadata = {
    title: siteData.title,
    description: siteData.description
};

export default function RootLayout({ children }) {
    return (
        <html lang="en">
            <body>
                <a className="skip-link" href="#main">Skip to content</a>
                <Header />
                <main id="main">{children}</main>
                <footer className="site-footer">
                    <p>{siteData.disclaimer}</p>
                </footer>
            </body>
        </html>
    );
}
