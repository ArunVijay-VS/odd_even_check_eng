import { beforeEach, describe, expect, it, vi } from "vitest";
import { render } from "vitest-browser-react";

import { checkNumber } from "../../src/api/oddEvenCheckClient";
import { OddEvenCheckerPage } from "../../src/pages/OddEvenCheckerPage";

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
