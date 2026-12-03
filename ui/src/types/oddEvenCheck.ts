/** Shapes from contracts/openapi.yaml, and the outcomes the screen acts on (ui-tasks.md F01). */

export type OddOrEven = "EVEN" | "ODD";

export interface CheckRequest {
  numberToCheck: string;
}

export interface CheckResult {
  checkedNumber: number;
  oddOrEven: OddOrEven;
}

export const REFUSAL_CODES = [
  "OEN-4001",
  "OEN-4002",
  "OEN-4003",
  "OEN-4004",
] as const;

export type RefusalCode = (typeof REFUSAL_CODES)[number];

export type CheckOutcome =
  | { kind: "result"; result: CheckResult }
  | { kind: "refused"; code: RefusalCode }
  | { kind: "unreachable" };
