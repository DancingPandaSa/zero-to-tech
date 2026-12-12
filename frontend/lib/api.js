import { createUuidV4 } from "./uuid.js";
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
    try {
        return createUuidV4().replaceAll("-", "");
    } catch {
        throw new ApiError("This browser cannot securely generate a request identifier.", { code: "CRYPTO_UNAVAILABLE" });
    }
}

// Shared by every endpoint: base URL, JSON, X-Request-ID and error handling.
// `credentials` and extra `headers` are used only by the history calls; other calls send exactly what they did before.
async function request(path, { method = "GET", body, credentials, headers } = {}) {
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
            headers: { "Content-Type": "application/json", "X-Request-ID": requestId, ...headers },
            body: body === undefined ? undefined : JSON.stringify(body),
            ...(credentials ? { credentials } : {})
        });
    } catch (cause) {
        throw new ApiError("Cannot reach the Germ Lab server.", { code: "NETWORK_ERROR", requestId });
    }

    const payload = await response.json().catch(() => null);   // null for 204 No Content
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

// Encode repeated symptom parameters without hardcoding a backend origin.
export function surveillanceQuery(parameters = {}) {
    const query = new URLSearchParams();
    for (const key of Object.keys(parameters).sort()) {
        const value = parameters[key];
        if (value === null || value === undefined || value === "") continue;
        for (const item of Array.isArray(value) ? value : [value]) query.append(key, String(item));
    }
    return query.toString();
}

function surveillanceRequest(endpoint, parameters) {
    const query = surveillanceQuery(parameters);
    return request(`/api/surveillance/${endpoint}${query ? `?${query}` : ""}`);
}

export const getSurveillanceSummary = (parameters = {}) => surveillanceRequest("summary", parameters);
export const getSurveillanceTrends = (parameters = {}) => surveillanceRequest("trends", parameters);
export const getSurveillanceSymptoms = (parameters = {}) => surveillanceRequest("symptoms", parameters);

// Share in-flight requests across Strict Mode effect replays, not a stale response cache.
const surveillanceInFlight = new Map();
export function getSurveillanceDashboard(parameters = {}) {
    const key = surveillanceQuery(parameters);
    if (!surveillanceInFlight.has(key)) {
        const pending = Promise.all([
            getSurveillanceSummary(parameters), getSurveillanceTrends(parameters), getSurveillanceSymptoms(parameters)
        ]).then(([summary, trends, symptoms]) => ({ summary, trends, symptoms }))
            .finally(() => surveillanceInFlight.delete(key));
        surveillanceInFlight.set(key, pending);
    }
    return surveillanceInFlight.get(key);
}

const outcomesInFlight = new Map();
export function getSurveillanceOutcomes(parameters) {
    const key = surveillanceQuery(parameters);
    if (!outcomesInFlight.has(key)) {
        const pending = surveillanceRequest("outcomes", parameters)
            .finally(() => outcomesInFlight.delete(key));
        outcomesInFlight.set(key, pending);
    }
    return outcomesInFlight.get(key);
}

// Versioned, precomputed research selections; share Strict Mode in-flight calls.
const researchInFlight = new Map();
export function getResearchLab(section = "catalog", parameters = {}) {
    if (!["catalog", "explorer", "baseline", "time-machine", "anomaly"].includes(section)) {
        return Promise.reject(new ApiError("Unknown research section.", { code: "INVALID_RESEARCH_SECTION" }));
    }
    const query = surveillanceQuery(parameters);
    const path = `/api/research/lab/${section}${query ? `?${query}` : ""}`;
    if (!researchInFlight.has(path)) researchInFlight.set(path, request(path).finally(() => researchInFlight.delete(path)));
    return researchInFlight.get(path);
}

// ----- Saved analysis history (docs/germ-detective/history-design.md, section 5.4) -----
// Only these calls send the HttpOnly session cookie (credentials: "include"). The CSRF token lives in memory only:
// after a reload getHistorySession() fetches it again, because the server can recompute it from the cookie.

let csrfToken = null;

function historyRequest(path, options = {}) {
    return request(`/api/history${path}`, { ...options, credentials: "include" });
}

export async function getHistorySession() {
    const info = await historyRequest("/session");
    csrfToken = info.csrf_token ?? null;
    return info;
}

// Saves and deletions carry the token. CSRF_FAILED (the server key changed, or another tab cleared the history)
// refreshes it once and retries once; any other error, or a second failure, goes to the caller.
async function withCsrf(path, options) {
    const send = () => historyRequest(path, { ...options, headers: csrfToken ? { "X-CSRF-Token": csrfToken } : {} });
    try {
        return await send();
    } catch (error) {
        if (error.code !== "CSRF_FAILED") throw error;
        await getHistorySession();
        return send();
    }
}

// body: { analysis, consent: true, save_message, idempotency_key, displayed }. 201 new or 200 repeat.
export async function saveAnalysis(body) {
    const saved = await withCsrf("", { method: "POST", body });
    csrfToken = saved.csrf_token;
    return saved;
}

export function listHistory(limit = 20) {
    return historyRequest(`?limit=${encodeURIComponent(limit)}`);
}

export function getHistoryRecord(id) {
    return historyRequest(`/${encodeURIComponent(id)}`);
}

export function deleteHistoryRecord(id) {
    return withCsrf(`/${encodeURIComponent(id)}`, { method: "DELETE" });
}

// Deletes every record and ends the session; the server also removes the cookie.
export async function clearHistory() {
    await withCsrf("", { method: "DELETE" });
    csrfToken = null;
}
