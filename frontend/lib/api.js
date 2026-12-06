
// Base URL of the FastAPI backend (from .env.local).
const API_URL = process.env.NEXT_PUBLIC_API_URL;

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

// Shared by every endpoint: base URL, JSON, X-Request-ID and error handling.
async function request(path, { method = "GET", body } = {}) {
    if (!API_URL) {
        throw new ApiError("NEXT_PUBLIC_API_URL is not set. Copy frontend/.env.example to .env.local.",
            { code: "CONFIG_MISSING" });
    }
    const requestId = newRequestId();
    const url = new URL(path, API_URL);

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

// Analyse symptoms (POST)
export function analyzeSymptoms({ message, answers, context }) {
    return request("/api/symptoms/analyze", {
        method: "POST",
        body: { message, answers, context }
    });
}

// Diagnostic test information (GET)
export function getTestInformation() {
    return request("/api/knowledge/tests");
}

// Prevention information (GET)
export function getPreventionInformation() {
    return request("/api/knowledge/prevention");
}

// Population-level research results (Phase 3). Takes no symptoms.
export function getCovidpredResearch() {
    return request("/api/research/covidpred");
}
