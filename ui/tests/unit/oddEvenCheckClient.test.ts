import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  CHECK_TIMEOUT_MS,
  checkNumber,
} from "../../src/api/oddEvenCheckClient";

const CHECK_URL = "/api/odd-even-checks";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function errorBody(errorCode: string): unknown {
  return {
    error: {
      errorCode,
      message: "any",
      correlationId: "3f2b6c1e-9a4d-4e2b-8c71-1d2e3f4a5b6c",
      timestamp: "2026-12-03T10:15:30Z",
    },
  };
}

function stubFetch(answer: () => Promise<Response>) {
  const fetchStub = vi.fn<typeof fetch>(answer);
  vi.stubGlobal("fetch", fetchStub);
  return fetchStub;
}

describe("F01 Call POST /api/odd-even-checks from the screen", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("sends the entry unchanged, as JSON, with no Authorization", async () => {
    const fetchStub = stubFetch(async () =>
      jsonResponse(200, { checkedNumber: 1000, oddOrEven: "EVEN" }),
    );

    await checkNumber(" +1,000 ");

    expect(fetchStub).toHaveBeenCalledOnce();
    const [url, init] = fetchStub.mock.calls[0];
    expect(url).toBe(CHECK_URL);
    expect(init?.method).toBe("POST");
    expect(init?.body).toBe('{"numberToCheck":" +1,000 "}');
    const headers = new Headers(init?.headers);
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(headers.has("Authorization")).toBe(false);
  });

  it.each([
    [7, "ODD"],
    [1000, "EVEN"],
  ] as const)(
    "200 → hands back %i and %s",
    async (checkedNumber, oddOrEven) => {
      stubFetch(async () => jsonResponse(200, { checkedNumber, oddOrEven }));

      expect(await checkNumber("x")).toEqual({
        kind: "result",
        result: { checkedNumber, oddOrEven },
      });
    },
  );

  it.each(["OEN-4001", "OEN-4002", "OEN-4003", "OEN-4004"])(
    "400 %s → hands back the code",
    async (code) => {
      stubFetch(async () => jsonResponse(400, errorBody(code)));

      expect(await checkNumber("x")).toEqual({ kind: "refused", code });
    },
  );

  it("400 OEN-4000 → can't be reached", async () => {
    stubFetch(async () => jsonResponse(400, errorBody("OEN-4000")));

    expect(await checkNumber("x")).toEqual({ kind: "unreachable" });
  });

  it.each([500, 502, 503])("%i → can't be reached", async (status) => {
    stubFetch(async () => jsonResponse(status, errorBody("OEN-5000")));

    expect(await checkNumber("x")).toEqual({ kind: "unreachable" });
  });

  it("no network → can't be reached", async () => {
    stubFetch(() => Promise.reject(new TypeError("Failed to fetch")));

    expect(await checkNumber("x")).toEqual({ kind: "unreachable" });
  });

  it("no answer within 5 seconds → can't be reached", async () => {
    stubFetch(() => new Promise<Response>(() => undefined));

    const outcome = checkNumber("x");
    await vi.advanceTimersByTimeAsync(CHECK_TIMEOUT_MS);

    expect(await outcome).toEqual({ kind: "unreachable" });
  });

  it("an answer after 5 seconds → can't be reached; the late answer is ignored", async () => {
    stubFetch(
      () =>
        new Promise<Response>((resolve) => {
          setTimeout(
            () =>
              resolve(
                jsonResponse(200, { checkedNumber: 8, oddOrEven: "EVEN" }),
              ),
            CHECK_TIMEOUT_MS + 1000,
          );
        }),
    );

    const outcome = checkNumber("8");
    await vi.advanceTimersByTimeAsync(CHECK_TIMEOUT_MS + 1000);

    expect(await outcome).toEqual({ kind: "unreachable" });
  });

  it("an answer just inside 5 seconds → handed back", async () => {
    stubFetch(
      () =>
        new Promise<Response>((resolve) => {
          setTimeout(
            () =>
              resolve(
                jsonResponse(200, { checkedNumber: 8, oddOrEven: "EVEN" }),
              ),
            CHECK_TIMEOUT_MS - 1,
          );
        }),
    );

    const outcome = checkNumber("8");
    await vi.advanceTimersByTimeAsync(CHECK_TIMEOUT_MS);

    expect(await outcome).toEqual({
      kind: "result",
      result: { checkedNumber: 8, oddOrEven: "EVEN" },
    });
  });
});
