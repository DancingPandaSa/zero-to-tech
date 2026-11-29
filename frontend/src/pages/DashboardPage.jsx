import WelcomeCard from "../components/WelcomeCard.jsx";
import BIDashboard from "../components/BIDashboard.jsx";
import AIChat from "../components/AIChat.jsx";

export default function DashboardPage() {
    return (
        <section id="bi-page"
                 className="tab-content active">

            <WelcomeCard />

            <BIDashboard />

            <AIChat />

        </section>
    );
}