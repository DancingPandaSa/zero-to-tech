import test from "node:test";
import assert from "node:assert/strict";
import { webcrypto } from "node:crypto";
import { readFileSync } from "node:fs";
import { createUuidV4 } from "../lib/uuid.js";

process.env.NEXT_PUBLIC_API_URL = "http://example.test";
const api = await import("../lib/api.js?uuid-regression");
const fallbackCrypto = { getRandomValues: bytes => webcrypto.getRandomValues(bytes) };
const headerFormat = /^[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}$/;

async function environment(crypto, fetch, run) {
    const original = Object.getOwnPropertyDescriptor(globalThis, "crypto");
    const originalFetch = globalThis.fetch;
    Object.defineProperty(globalThis, "crypto", { configurable: true, value: crypto });
    globalThis.fetch = fetch;
    try { await run(); }
    finally { Object.defineProperty(globalThis, "crypto", original); globalThis.fetch = originalFetch; }
}

test("HTTP-compatible crypto fallback sends the existing 32-hex request header before fetching", async () => {
    let calls = 0;
    await environment(fallbackCrypto, async (url, options) => {
        calls++; assert.match(options.headers["X-Request-ID"], headerFormat);
        assert.equal(options.credentials, undefined);
        return new Response(JSON.stringify({ data: { exact: 0 } }));
    }, async () => {
        assert.deepEqual(await api.getResearchLab("explorer"), { data: { exact: 0 } });
        assert.equal(calls, 1);
    });
});

test("no cryptographic API produces an explicit standard error and sends no request", async () => {
    let calls = 0;
    await environment(undefined, async () => { calls++; }, async () => {
        await assert.rejects(api.getSurveillanceSummary(), e => e instanceof api.ApiError && e.code === "CRYPTO_UNAVAILABLE" && e.requestId === null);
        assert.equal(calls, 0);
    });
});

test("fallback preserves the existing network-error code and generated request ID", async () => {
    await environment(fallbackCrypto, async () => { throw new TypeError("Synthetic offline"); }, async () => {
        await assert.rejects(api.getTestInformation(), e => e.code === "NETWORK_ERROR" && headerFormat.test(e.requestId));
    });
});

test("fallback preserves backend status, error code and backend request ID", async () => {
    await environment(fallbackCrypto, async () => new Response(JSON.stringify({ error: { code: "SYNTHETIC_DENIED", message: "Synthetic rejection", request_id: "server-trace" } }), { status: 403 }), async () => {
        await assert.rejects(api.getPreventionInformation(), e => e.status === 403 && e.code === "SYNTHETIC_DENIED" && e.requestId === "server-trace");
    });
});

test("Germ Detective draft/idempotency UUIDs use the shared secure utility", () => {
    const source = readFileSync("components/GermDetective.jsx", "utf8");
    assert.match(source, /const newKey = \(\) => createUuidV4\(\)/);
    assert.doesNotMatch(source, /crypto\.randomUUID/);
});

test("available native UUID generation keeps the provider binding and UUID unchanged", () => {
    const provider = { randomUUID() { assert.equal(this, provider); return "12345678-1234-4123-8123-123456789abc"; }, getRandomValues() { assert.fail("Fallback must not run"); } };
    assert.equal(createUuidV4(provider), "12345678-1234-4123-8123-123456789abc");
});

test("fallback uses exactly 16 random bytes with UUID v4 version and variant bits", () => {
    const provider = { getRandomValues(bytes) { assert.equal(this, provider); assert.equal(bytes.length, 16); bytes.fill(255); return bytes; } };
    assert.equal(createUuidV4(provider), "ffffffff-ffff-4fff-bfff-ffffffffffff");
    assert.equal(createUuidV4({getRandomValues: bytes => bytes.fill(0)}), "00000000-0000-4000-8000-000000000000");
});

test("fallback produces canonical UUIDs without Math.random", () => {
    const original = Math.random;
    Math.random = () => { throw new Error("Insecure generator called"); };
    try {
        const ids = Array.from({length:100}, () => createUuidV4(fallbackCrypto));
        assert.equal(new Set(ids).size, 100);
        for (const id of ids) assert.match(id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    } finally { Math.random = original; }
});

test("utility fails explicitly when neither cryptographic method is available", () => {
    assert.throws(() => createUuidV4({}), e => e.code === "CRYPTO_UNAVAILABLE");
});
