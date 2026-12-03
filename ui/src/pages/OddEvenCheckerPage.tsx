import { useId, useState } from "react";

const TITLE = "Odd or Even Checker";
const NUMBER_LABEL = "Number";
const CHECK_LABEL = "Check";
const CLEAR_LABEL = "Clear";

export function OddEvenCheckerPage() {
  const numberFieldId = useId();
  const [entry, setEntry] = useState("");

  return (
    <main className="checker">
      <h1>{TITLE}</h1>
      <div className="checker-field">
        <label htmlFor={numberFieldId}>{NUMBER_LABEL}</label>
        {/* Plain text, not a numeric field, so the entry stays exactly as typed. */}
        <input
          id={numberFieldId}
          type="text"
          value={entry}
          onChange={(event) => setEntry(event.target.value)}
        />
      </div>
      <div className="checker-actions">
        <button type="button" className="checker-primary">
          {CHECK_LABEL}
        </button>
        <button type="button" className="checker-secondary">
          {CLEAR_LABEL}
        </button>
      </div>
    </main>
  );
}
