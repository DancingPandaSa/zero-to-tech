
import PageHeading from "../../components/PageHeading.jsx";
import WelcomeCard from "../../components/WelcomeCard.jsx";
import BIDashboard from "../../components/BIDashboard.jsx";
import AIChat from "../../components/AIChat.jsx";

import { dashboardData } from "../../data/pageData.js";

export default function DashboardPage() {
    return (
        <section id="bi-page" className="tab-content active">

            <PageHeading
                title={dashboardData.title}
                subtitle={dashboardData.subtitle}
            />

            <WelcomeCard />

            <BIDashboard />

            <AIChat />

        </section>
    );
}
