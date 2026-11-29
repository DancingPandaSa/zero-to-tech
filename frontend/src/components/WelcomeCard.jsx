
import { useState } from "react";
import "../css/Welcome.css";

export default function WelcomeCard() {

    const [message, setMessage] = useState(
        "Welcome to the Hospital Infection Dashboard."
    );

    return (
        <div className="card">

            <h2>Infection Statistics</h2>

            <p id="msg">{message}</p>

            <button
                id="update-button"
                onClick={() =>
                    setMessage("Dashboard updated successfully!")
                }
            >
                Update Message
            </button>

        </div>
    );
}
