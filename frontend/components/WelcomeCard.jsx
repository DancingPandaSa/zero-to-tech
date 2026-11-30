"use client";
import { useState } from "react";
import { dashboardData } from "../data/pageData.js";
import "../css/welcome.css";

export default function WelcomeCard() {

    const [message, setMessage] = useState(
        dashboardData.welcomeMessage
    );

    return (
        <div className="card">

            <p id="msg">{message}</p>

            <button
                id="update-button"
                onClick={() =>
                    setMessage(dashboardData.updatedMessage)
                }
            >
                Update Message
            </button>

        </div>
    );
}