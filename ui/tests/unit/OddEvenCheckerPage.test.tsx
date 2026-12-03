import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { page as browserPage, type Locator } from "vitest/browser";
import { render } from "vitest-browser-react";

import {
  CHECK_TIMEOUT_MS,
  checkNumber,
} from "../../src/api/oddEvenCheckClient";
import { OddEvenCheckerPage } from "../../src/pages/OddEvenCheckerPage";
import type { CheckOutcome } from "../../src/types/oddEvenCheck";

vi.mock(import("../../src/api/oddEvenCheckClient"), async (importOriginal) => ({
  ...(await importOriginal()),
  checkNumber: vi.fn(),
}));

const checkNumberMock = vi.mocked(checkNumber);

async function renderPage() {
  const screen = await render(<OddEvenCheckerPage />);
  return {
    screen,
    heading: screen.getByRole("heading", { name: "Odd or Even Checker" }),
    numberField: screen.getByRole("textbox", { name: "Number" }),
    checkButton: screen.getByRole("button", { name: "Check" }),
    clearButton: screen.getByRole("button", { name: "Clear" }),
    result: screen.getByRole("status"),
  };
}

/** Lets a late answer finish rendering, so a test can prove it was ignored. */
function settle(): Promise<void> {
  return new Promise((done) => setTimeout(done, 50));
}

function textOf(locator: Locator): string | null {
  return locator.query()?.textContent ?? null;
}

function resultOutcome(
  checkedNumber: number,
  oddOrEven: "EVEN" | "ODD",
): CheckOutcome {
  return { kind: "result", result: { checkedNumber, oddOrEven } };
}

function deferredOutcome() {
  let resolve: (outcome: CheckOutcome) => void = () => undefined;
  const promise = new Promise<CheckOutcome>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

beforeEach(() => {
  checkNumberMock.mockReset();
});

describe("F02 Add the Odd or Even Checker screen", () => {
  it("opens with the title, an empty text field, Check and Clear, and no result or message", async () => {
    const page = await renderPage();

    await expect.element(page.heading).toBeVisible();
    await expect.element(page.numberField).toHaveValue("");
    await expect.element(page.numberField).toHaveAttribute("type", "text");
    await expect.element(page.checkButton).toBeEnabled();
    await expect.element(page.clearButton).toBeEnabled();
    await expect.element(page.result).not.toBeInTheDocument();
    await expect.element(page.numberField).not.toHaveAttribute("aria-invalid");
    expect(checkNumberMock).not.toHaveBeenCalled();
  });
});

describe("F03 Check a number and show its result", () => {
  it("EVEN: '<checkedNumber> is an Even number', and the field keeps the entry as typed", async () => {
    checkNumberMock.mockResolvedValue(resultOutcome(1000, "EVEN"));
    const page = await renderPage();

    await page.numberField.fill("1,000");
    await page.checkButton.click();

    await expect.poll(() => textOf(page.result)).toBe("1000 is an Even number");
    await expect.element(page.numberField).toHaveValue("1,000");
    expect(checkNumberMock).toHaveBeenCalledExactlyOnceWith("1,000");
  });

  it("ODD: '<checkedNumber> is an Odd number'", async () => {
    checkNumberMock.mockResolvedValue(resultOutcome(7, "ODD"));
    const page = await renderPage();

    await page.numberField.fill("7");
    await page.checkButton.click();

    await expect.poll(() => textOf(page.result)).toBe("7 is an Odd number");
  });

  it("a new result replaces the earlier one", async () => {
    checkNumberMock
      .mockResolvedValueOnce(resultOutcome(7, "ODD"))
      .mockResolvedValueOnce(resultOutcome(8, "EVEN"));
    const page = await renderPage();

    await page.numberField.fill("7");
    await page.checkButton.click();
    await expect.element(page.result).toHaveTextContent("7 is an Odd number");
    await page.numberField.fill("8");
    await page.checkButton.click();

    await expect.poll(() => textOf(page.result)).toBe("8 is an Even number");
  });

  it("two checks whose answers arrive out of order: only the second one's result is shown", async () => {
    const first = deferredOutcome();
    const second = deferredOutcome();
    checkNumberMock
      .mockReturnValueOnce(first.promise)
      .mockReturnValueOnce(second.promise);
    const page = await renderPage();

    await page.numberField.fill("8");
    await page.checkButton.click();
    // Check is disabled while a check is in progress (F07); Clear returns the screen to
    // Empty, where Check is enabled (frame 1), so a second check can start before the first answers.
    await page.clearButton.click();
    await page.numberField.fill("9");
    await page.checkButton.click();
    second.resolve(resultOutcome(9, "ODD"));
    await expect.poll(() => textOf(page.result)).toBe("9 is an Odd number");
    first.resolve(resultOutcome(8, "EVEN"));
    await settle();

    await expect.poll(() => textOf(page.result)).toBe("9 is an Odd number");
    expect(checkNumberMock).toHaveBeenCalledTimes(2);
  });
});

describe("F08 Lay out the screen for mobile, tablet and desktop", () => {
  const SIDE_MARGIN_PX = 16;
  const MAX_WIDTH_PX = 480;

  afterEach(async () => {
    await browserPage.viewport(1280, 800);
  });

  async function layoutAt(width: number) {
    await browserPage.viewport(width, 800);
    const page = await renderPage();
    const screenBox = page.screen
      .getByRole("main")
      .element()
      .getBoundingClientRect();
    const checkBox = page.checkButton.element().getBoundingClientRect();
    const clearBox = page.clearButton.element().getBoundingClientRect();
    return { screenBox, checkBox, clearBox };
  }

  it("599px: mobile, single column, full width with side margins, Check and Clear side by side", async () => {
    const { screenBox, checkBox, clearBox } = await layoutAt(599);

    expect(screenBox.left).toBe(SIDE_MARGIN_PX);
    expect(screenBox.width).toBe(599 - 2 * SIDE_MARGIN_PX);
    expect(clearBox.top).toBe(checkBox.top);
    expect(clearBox.left).toBeGreaterThan(checkBox.right);
  });

  it("600px: desktop, single column, centred, max width 480px", async () => {
    const { screenBox } = await layoutAt(600);

    expect(screenBox.width).toBe(MAX_WIDTH_PX);
    expect(screenBox.left).toBe((600 - MAX_WIDTH_PX) / 2);
  });

  it("1280px: desktop, single column, centred, max width 480px", async () => {
    const { screenBox } = await layoutAt(1280);

    expect(screenBox.width).toBe(MAX_WIDTH_PX);
    expect(screenBox.left).toBe((1280 - MAX_WIDTH_PX) / 2);
  });
});

describe("F04 Show the message for a refused number", () => {
  it.each([
    ["OEN-4001", "", "Please enter a number"],
    ["OEN-4002", "12abc", "Please enter a valid number"],
    ["OEN-4003", "4.5", "Please enter a whole number"],
    [
      "OEN-4004",
      "1000000000",
      "Please enter a number between -999999999 and 999999999",
    ],
  ] as const)(
    "%s: its message under the Number field, the earlier result replaced, focus on the field",
    async (code, entry, message) => {
      checkNumberMock
        .mockResolvedValueOnce(resultOutcome(7, "ODD"))
        .mockResolvedValueOnce({ kind: "refused", code });
      const page = await renderPage();
      await page.numberField.fill("7");
      await page.checkButton.click();
      await expect.element(page.result).toBeVisible();

      await page.numberField.fill(entry);
      await page.checkButton.click();

      await expect
        .element(page.screen.getByText(message, { exact: true }))
        .toBeVisible();
      await expect
        .element(page.numberField)
        .toHaveAccessibleDescription(message);
      await expect
        .element(page.numberField)
        .toHaveAttribute("aria-invalid", "true");
      await expect.element(page.numberField).toHaveFocus();
      await expect.element(page.numberField).toHaveValue(entry);
      await expect.element(page.result).not.toBeInTheDocument();
    },
  );

  it("a result after a message replaces the message", async () => {
    checkNumberMock
      .mockResolvedValueOnce({ kind: "refused", code: "OEN-4002" })
      .mockResolvedValueOnce(resultOutcome(8, "EVEN"));
    const page = await renderPage();
    await page.numberField.fill("abc");
    await page.checkButton.click();
    const message = page.screen.getByText("Please enter a valid number", {
      exact: true,
    });
    await expect.element(message).toBeVisible();

    await page.numberField.fill("8");
    await page.checkButton.click();

    await expect.poll(() => textOf(page.result)).toBe("8 is an Even number");
    await expect.element(message).not.toBeInTheDocument();
    await expect.element(page.numberField).not.toHaveAttribute("aria-invalid");
  });
});

describe("F05 Show the try-again message when the checker can't be reached", () => {
  const UNREACHABLE_MESSAGE =
    "Unable to check the number right now. Please try again.";

  it("can't be reached: the message under the Number field, the earlier result replaced, focus on the field", async () => {
    checkNumberMock
      .mockResolvedValueOnce(resultOutcome(7, "ODD"))
      .mockResolvedValueOnce({ kind: "unreachable" });
    const page = await renderPage();
    await page.numberField.fill("7");
    await page.checkButton.click();
    await expect.element(page.result).toBeVisible();

    await page.checkButton.click();

    await expect
      .element(page.screen.getByText(UNREACHABLE_MESSAGE, { exact: true }))
      .toBeVisible();
    await expect
      .element(page.numberField)
      .toHaveAccessibleDescription(UNREACHABLE_MESSAGE);
    await expect.element(page.numberField).toHaveFocus();
    await expect.element(page.numberField).toHaveValue("7");
    await expect.element(page.result).not.toBeInTheDocument();
  });
});

describe("F06 Clear the entry and the result", () => {
  it("Clear: no API call made; the field is empty and the result is removed", async () => {
    checkNumberMock.mockResolvedValueOnce(resultOutcome(7, "ODD"));
    const page = await renderPage();
    await page.numberField.fill("7");
    await page.checkButton.click();
    await expect.element(page.result).toBeVisible();

    await page.clearButton.click();

    await expect.element(page.numberField).toHaveValue("");
    await expect.element(page.result).not.toBeInTheDocument();
    expect(checkNumberMock).toHaveBeenCalledTimes(1);
  });

  it("Clear after a message removes the message", async () => {
    checkNumberMock.mockResolvedValueOnce({
      kind: "refused",
      code: "OEN-4002",
    });
    const page = await renderPage();
    await page.numberField.fill("abc");
    await page.checkButton.click();
    const message = page.screen.getByText("Please enter a valid number", {
      exact: true,
    });
    await expect.element(message).toBeVisible();

    await page.clearButton.click();

    await expect.element(message).not.toBeInTheDocument();
    await expect.element(page.numberField).toHaveValue("");
    await expect.element(page.numberField).not.toHaveAttribute("aria-invalid");
  });

  it("Clear on an empty screen changes nothing and shows no message", async () => {
    const page = await renderPage();

    await page.clearButton.click();

    await expect.element(page.numberField).toHaveValue("");
    await expect.element(page.result).not.toBeInTheDocument();
    await expect.element(page.numberField).not.toHaveAttribute("aria-invalid");
    expect(checkNumberMock).not.toHaveBeenCalled();
  });

  it("Clear while a check is in progress: that answer is ignored and the screen stays empty", async () => {
    const pending = deferredOutcome();
    checkNumberMock.mockReturnValueOnce(pending.promise);
    const page = await renderPage();
    await page.numberField.fill("8");
    await page.checkButton.click();

    await page.clearButton.click();
    pending.resolve(resultOutcome(8, "EVEN"));
    await settle();

    await expect.element(page.numberField).toHaveValue("");
    await expect.element(page.result).not.toBeInTheDocument();
  });
});

describe("F07 Show the loading state", () => {
  it("while a check is in progress: Check disabled, the field and Clear usable, the earlier result stays", async () => {
    const pending = deferredOutcome();
    checkNumberMock
      .mockResolvedValueOnce(resultOutcome(7, "ODD"))
      .mockReturnValueOnce(pending.promise);
    const page = await renderPage();
    await page.numberField.fill("7");
    await page.checkButton.click();
    await expect.poll(() => textOf(page.result)).toBe("7 is an Odd number");

    await page.numberField.fill("8");
    await page.checkButton.click();

    await expect.element(page.checkButton).toBeDisabled();
    await expect.element(page.clearButton).toBeEnabled();
    await page.numberField.fill("80");
    await expect.element(page.numberField).toHaveValue("80");
    await expect.poll(() => textOf(page.result)).toBe("7 is an Odd number");
    pending.resolve(resultOutcome(8, "EVEN"));
  });

  it("when the answer arrives: Check is enabled again", async () => {
    const pending = deferredOutcome();
    checkNumberMock.mockReturnValueOnce(pending.promise);
    const page = await renderPage();
    await page.numberField.fill("8");
    await page.checkButton.click();
    await expect.element(page.checkButton).toBeDisabled();

    pending.resolve(resultOutcome(8, "EVEN"));

    await expect.poll(() => textOf(page.result)).toBe("8 is an Even number");
    await expect.element(page.checkButton).toBeEnabled();
  });

  it("when the 5-second wait runs out: Check is enabled again", async () => {
    vi.useFakeTimers();
    try {
      checkNumberMock.mockImplementationOnce(
        () =>
          new Promise<CheckOutcome>((resolve) => {
            setTimeout(
              () => resolve({ kind: "unreachable" }),
              CHECK_TIMEOUT_MS,
            );
          }),
      );
      const page = await renderPage();
      await page.numberField.fill("8");
      await page.checkButton.click();
      await vi.advanceTimersByTimeAsync(CHECK_TIMEOUT_MS - 1);
      expect(page.checkButton.element()).toBeDisabled();

      await vi.advanceTimersByTimeAsync(1);
      vi.useRealTimers();

      await expect.element(page.checkButton).toBeEnabled();
      await expect
        .element(
          page.screen.getByText(
            "Unable to check the number right now. Please try again.",
            {
              exact: true,
            },
          ),
        )
        .toBeVisible();
    } finally {
      vi.useRealTimers();
    }
  });

  it("Clear while a check is in progress: the screen is Empty again, with Check enabled", async () => {
    checkNumberMock.mockReturnValueOnce(deferredOutcome().promise);
    const page = await renderPage();
    await page.numberField.fill("8");
    await page.checkButton.click();
    await expect.element(page.checkButton).toBeDisabled();

    await page.clearButton.click();

    await expect.element(page.checkButton).toBeEnabled();
  });
});
