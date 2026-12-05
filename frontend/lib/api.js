
// API 基礎網址
const API_URL = process.env.NEXT_PUBLIC_API_URL;

// 1. 取得感染統計資料（GET）
export async function getInfections() {

    const response = await fetch(
        `${API_URL}/api/infections`
    );

    if (!response.ok) {
        throw new Error("Failed to fetch infections");
    }

    return response.json();
}

// 2. 取得地圖資料（GET）
export async function getInfectionMap() {

    const response = await fetch(
        `${API_URL}/api/infections/map`
    );

    if (!response.ok) {
        throw new Error("Failed to fetch map data");
    }

    return response.json();
}

// 3. 向後端提交 AI 問題（POST）
export async function sendChatMessage(message) {

    const response = await fetch(
        `${API_URL}/api/chat`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        }
    );

    if (!response.ok) {
        throw new Error("Failed to send message");
    }

    return response.json();
}
