import { describe, expect, it } from "vitest";

import { normalizeTicker } from "./tickers";

describe("normalizeTicker", () => {
  it("приводит к верхнему регистру и обрезает пробелы", () => {
    expect(normalizeTicker("  nvda ")).toBe("NVDA");
    expect(normalizeTicker("brk-b")).toBe("BRK-B");
    expect(normalizeTicker("^GSPC")).toBe("^GSPC");
  });
  it("отклоняет пустое, длинное и содержащее недопустимые символы", () => {
    expect(normalizeTicker("  ")).toBeNull();
    expect(normalizeTicker("A".repeat(16))).toBeNull();
    expect(normalizeTicker("AA PL")).toBeNull();
    expect(normalizeTicker("AAPL;")).toBeNull();
  });
});
