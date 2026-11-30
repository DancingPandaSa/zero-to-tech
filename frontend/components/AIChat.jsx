"use client";
import { useState } from "react";
import "../css/ai.css";

export default function AIChat() {

    const [question, setQuestion] = useState("");
    const [answer, setAnswer] = useState("");

    function handleSubmit(event) {
        event.preventDefault();

        if (!question.trim()) {
            return;
        }

        setAnswer("Your question is: " + question);
    }

    return (
        <div className="card">

            <h2>AI Question &amp; Answer</h2>

            <label htmlFor="question-input">
                What is your question?
            </label>

            <form id="qa-form" onSubmit={handleSubmit}>

                <input
                    id="question-input"
                    type="text"
                    placeholder="Enter your question..."
                    value={question}
                    onChange={(event) =>
                        setQuestion(event.target.value)
                    }
                />

                <button type="submit">
                    Ask AI
                </button>

            </form>

            <p id="answer" aria-live="polite">
                {answer}
            </p>

        </div>
    );
}
