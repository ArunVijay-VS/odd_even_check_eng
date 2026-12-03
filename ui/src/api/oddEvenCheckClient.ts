import {
  REFUSAL_CODES,
  type CheckOutcome,
  type CheckRequest,
  type CheckResult,
  type RefusalCode,
} from "../types/oddEvenCheck";

/** D-004: wait at most 5 seconds for an answer. */
export const CHECK_TIMEOUT_MS = 5000;

const CHECK_PATH = "/api/odd-even-checks";
const UNREACHABLE: CheckOutcome = { kind: "unreachable" };

/**
 * POST /api/odd-even-checks with the entry exactly as typed. Every answer the screen
 * doesn't show as a result or a refusal (OEN-4000, 5xx, no network, no answer) is "unreachable".
 */
export async function checkNumber(
  numberToCheck: string,
  baseUrl: string = import.meta.env.VITE_API_BASE_URL ?? "",
): Promise<CheckOutcome> {
  const controller = new AbortController();
  let timeoutId: ReturnType<typeof setTimeout> | undefined;
  const timedOut = new Promise<CheckOutcome>((resolve) => {
    timeoutId = setTimeout(() => {
      controller.abort();
      resolve(UNREACHABLE);
    }, CHECK_TIMEOUT_MS);
  });

  try {
    return await Promise.race([
      send(numberToCheck, baseUrl, controller.signal),
      timedOut,
    ]);
  } finally {
    clearTimeout(timeoutId);
  }
}

async function send(
  numberToCheck: string,
  baseUrl: string,
  signal: AbortSignal,
): Promise<CheckOutcome> {
  const request: CheckRequest = { numberToCheck };
  try {
    const response = await fetch(`${baseUrl}${CHECK_PATH}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal,
    });
    return toOutcome(response.status, await response.json());
  } catch {
    // Network failure, abort or a body that isn't JSON: all mean the checker can't be reached.
    return UNREACHABLE;
  }
}

function toOutcome(status: number, body: unknown): CheckOutcome {
  if (status === 200 && isCheckResult(body)) {
    return { kind: "result", result: body };
  }
  const code = status === 400 ? refusalCode(body) : undefined;
  return code ? { kind: "refused", code } : UNREACHABLE;
}

function isCheckResult(body: unknown): body is CheckResult {
  if (typeof body !== "object" || body === null) return false;
  const { checkedNumber, oddOrEven } = body as Record<string, unknown>;
  return (
    Number.isInteger(checkedNumber) &&
    (oddOrEven === "EVEN" || oddOrEven === "ODD")
  );
}

function refusalCode(body: unknown): RefusalCode | undefined {
  if (typeof body !== "object" || body === null) return undefined;
  const error = (body as { error?: { errorCode?: unknown } }).error;
  const code = error?.errorCode;
  return REFUSAL_CODES.find((refusal) => refusal === code);
}
