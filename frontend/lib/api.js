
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

// ==============================
// Germ Detective
// ==============================

// Error with enough detail to trace a failure in the backend log (requestId).
export class ApiError extends Error {
    constructor(message, { status = null, code = "UNKNOWN", requestId = null, fields = [] } = {}) {
        super(message);
        this.name = "ApiError";
        this.status = status;
        this.code = code;
        this.requestId = requestId;
        this.fields = fields;
    }
}

function newRequestId() {
    return crypto.randomUUID().replaceAll("-", "");
}

// Shared by every new endpoint: base URL, JSON, X-Request-ID and error handling.
async function request(path, { method = "GET", query, body } = {}) {
    if (!API_URL) {
        throw new ApiError("NEXT_PUBLIC_API_URL is not set. Copy frontend/.env.example to .env.local.",
            { code: "CONFIG_MISSING" });
    }
    const requestId = newRequestId();
    const url = new URL(path, API_URL);
    Object.entries(query ?? {}).forEach(([key, value]) => url.searchParams.set(key, value));

    let response;
    try {
        response = await fetch(url, {
            method,
            headers: { "Content-Type": "application/json", "X-Request-ID": requestId },
            body: body === undefined ? undefined : JSON.stringify(body)
        });
    } catch (cause) {
        throw new ApiError("Cannot reach the Germ Lab server.", { code: "NETWORK_ERROR", requestId });
    }

    const payload = await response.json().catch(() => null);
    if (!response.ok) {
        const error = payload?.error;
        throw new ApiError(error?.message ?? `Request failed with status ${response.status}.`, {
            status: response.status,
            code: error?.code ?? "HTTP_ERROR",
            requestId: error?.request_id ?? response.headers.get("X-Request-ID") ?? requestId,
            fields: error?.fields ?? []
        });
    }
    return payload;
}

// 4. 分析症狀（POST）
export function analyzeSymptoms({ message, locale, answers, context }) {
    return request("/api/symptoms/analyze", {
        method: "POST",
        body: { message, locale, answers, context }
    });
}

// 5. 檢驗資訊（GET）
export function getTestInformation(locale) {
    return request("/api/knowledge/tests", { query: { locale } });
}

// 6. 預防資訊（GET）
export function getPreventionInformation(locale) {
    return request("/api/knowledge/prevention", { query: { locale } });
}
