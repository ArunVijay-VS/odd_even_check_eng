import type { RefusalCode } from "../types/oddEvenCheck";

/** Word for word from ui-design.md section 8 and api-tasks.md Error codes. */
export const REFUSAL_MESSAGES: Record<RefusalCode, string> = {
  "OEN-4001": "Please enter a number",
  "OEN-4002": "Please enter a valid number",
  "OEN-4003": "Please enter a whole number",
  "OEN-4004": "Please enter a number between -999999999 and 999999999",
};

/** OEN-4000, OEN-5000, no network, or no answer within 5 seconds (AC-04, D-004). */
export const UNREACHABLE_MESSAGE =
  "Unable to check the number right now. Please try again.";
