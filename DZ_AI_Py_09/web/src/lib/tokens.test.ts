import { describe, expect, it } from "vitest";

import { describePrices, formatCount, parseUtc, remainingShare, tokenLevel } from "./tokens";

describe("tokenLevel", () => {
  it("различает достаточный, малый и нулевой остаток", () => {
    expect(tokenLevel(200, 200)).toBe("ok");
    expect(tokenLevel(41, 200)).toBe("ok");
    expect(tokenLevel(40, 200)).toBe("low"); // ровно 20% — уже предупреждение
    expect(tokenLevel(1, 200)).toBe("low");
    expect(tokenLevel(0, 200)).toBe("empty");
  });

  it("лимит 0 означает «использовать нельзя», а не «всё в порядке»", () => {
    expect(tokenLevel(0, 0)).toBe("empty");
    expect(tokenLevel(5, 0)).toBe("empty");
  });
});

describe("remainingShare", () => {
  it("возвращает долю от 0 до 1", () => {
    expect(remainingShare(50, 200)).toBe(0.25);
    expect(remainingShare(0, 200)).toBe(0);
    expect(remainingShare(300, 200)).toBe(1);
    expect(remainingShare(-5, 200)).toBe(0);
  });

  it("не делит на ноль при нулевом лимите", () => {
    expect(remainingShare(0, 0)).toBe(0);
  });
});

describe("parseUtc", () => {
  const expected = Date.UTC(2026, 11, 17, 0, 0, 0);

  it("читает время без пояса как UTC", () => {
    expect(parseUtc("2026-12-17T00:00:00")).toBe(expected);
  });

  it("не меняет время, где пояс указан", () => {
    expect(parseUtc("2026-12-17T00:00:00Z")).toBe(expected);
    expect(parseUtc("2026-12-17T02:00:00+02:00")).toBe(expected);
    expect(parseUtc("2026-12-16T22:00:00-02:00")).toBe(expected);
  });

  it("знак минус в дате не принимается за часовой пояс", () => {
    expect(parseUtc("2026-12-17T00:00:00.123456")).toBe(expected + 123);
  });
});

describe("describePrices", () => {
  it("перечисляет цены моделей и множитель бэктеста", () => {
    const usage = { prices: { Naive: 1, "Chronos-Bolt": 5 }, backtest_multiplier: 7 };
    expect(describePrices(usage)).toBe("Прогноз: Naive — 1, Chronos-Bolt — 5. Бэктест стоит в 7 раз больше прогноза.");
  });
});

describe("formatCount", () => {
  it("группирует тысячи по-русски", () => {
    expect(formatCount(1500).replace(/\s/g, " ")).toBe("1 500");
  });
});
