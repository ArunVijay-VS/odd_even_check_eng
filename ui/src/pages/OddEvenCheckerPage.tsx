import { useId, useRef, useState } from "react";

import { checkNumber } from "../api/oddEvenCheckClient";
import { REFUSAL_MESSAGES, UNREACHABLE_MESSAGE } from "../constants/messages";
import "./OddEvenCheckerPage.css";
import type { CheckOutcome, CheckResult } from "../types/oddEvenCheck";

const TITLE = "Odd or Even Checker";
const NUMBER_LABEL = "Number";
const CHECK_LABEL = "Check";
const CLEAR_LABEL = "Clear";

type Shown =
  | { kind: "nothing" }
  | { kind: "result"; text: string }
  | { kind: "message"; text: string };

const NOTHING: Shown = { kind: "nothing" };

function resultSentence({ checkedNumber, oddOrEven }: CheckResult): string {
  const type = oddOrEven === "EVEN" ? "Even" : "Odd";
  return `${checkedNumber} is an ${type} number`;
}

export function OddEvenCheckerPage() {
  const numberFieldId = useId();
  const messageId = useId();
  const numberField = useRef<HTMLInputElement>(null);
  const [entry, setEntry] = useState("");
  const [shown, setShown] = useState<Shown>(NOTHING);
  const [isChecking, setIsChecking] = useState(false);
  // Only the latest check's answer is shown; an earlier answer arriving late is ignored.
  const latestCheck = useRef(0);
  const hasMessage = shown.kind === "message";

  async function handleCheck() {
    const thisCheck = ++latestCheck.current;
    setIsChecking(true);
    const outcome = await checkNumber(entry);
    if (thisCheck === latestCheck.current) {
      setIsChecking(false);
      show(outcome);
    }
  }

  function show(outcome: CheckOutcome) {
    if (outcome.kind === "result") {
      setShown({ kind: "result", text: resultSentence(outcome.result) });
    } else if (outcome.kind === "refused") {
      showMessage(REFUSAL_MESSAGES[outcome.code]);
    } else {
      showMessage(UNREACHABLE_MESSAGE);
    }
  }

  function handleClear() {
    // Moving on from the check in progress makes its answer stale, so it is ignored.
    latestCheck.current++;
    setIsChecking(false);
    setEntry("");
    setShown(NOTHING);
  }

  function showMessage(text: string) {
    setShown({ kind: "message", text });
    numberField.current?.focus();
  }

  return (
    <main className="checker">
      <h1>{TITLE}</h1>
      <div className="checker-field">
        <label htmlFor={numberFieldId}>{NUMBER_LABEL}</label>
        {/* Plain text, not a numeric field, so the entry stays exactly as typed. */}
        <input
          ref={numberField}
          id={numberFieldId}
          type="text"
          value={entry}
          onChange={(event) => setEntry(event.target.value)}
          aria-invalid={hasMessage || undefined}
          aria-describedby={hasMessage ? messageId : undefined}
        />
        {hasMessage && (
          <p id={messageId} className="checker-message">
            {shown.text}
          </p>
        )}
      </div>
      <div className="checker-actions">
        <button
          type="button"
          className="checker-primary"
          onClick={handleCheck}
          disabled={isChecking}
        >
          {CHECK_LABEL}
        </button>
        <button
          type="button"
          className="checker-secondary"
          onClick={handleClear}
        >
          {CLEAR_LABEL}
        </button>
      </div>
      {shown.kind === "result" && (
        <div className="checker-result" role="status">
          {shown.text}
        </div>
      )}
    </main>
  );
}
