import { describe, expect, it } from "vitest";

import { movingAverage, niceTicks, pctChange, sharpMoves } from "./series";

describe("movingAverage", () => {
  it("даёт null, пока окно не заполнено", () => {
    expect(movingAverage([1, 2, 3, 4, 5], 3)).toEqual([null, null, 2, 3, 4]);
  });
  it("окно 1 возвращает сам ряд", () => {
    expect(movingAverage([4, 8], 1)).toEqual([4, 8]);
  });
});

describe("pctChange", () => {
  it("считает изменение за lag шагов в процентах", () => {
    expect(pctChange([100, 110, 121], 1)).toEqual([null, expect.closeTo(10, 9), expect.closeTo(10, 9)]);
    expect(pctChange([100, 110, 121], 2)[2]).toBeCloseTo(21, 9);
  });
});

describe("sharpMoves", () => {
  it("находит рост и падение на 3% и больше за 5 шагов", () => {
    const values = [100, 100, 100, 100, 100, 104, 100, 100, 100, 100, 100, 95];
    const { up, down } = sharpMoves(values);
    expect(up).toEqual([5]);
    expect(down).toEqual([10, 11]); // 104 → 100 даёт −3,85%, 100 → 95 даёт −5%
  });
});

describe("niceTicks", () => {
  it("возвращает круглые деления внутри диапазона", () => {
    const ticks = niceTicks(103, 187, 5);
    expect(ticks.every((v) => v >= 103 && v <= 187)).toBe(true);
    expect(ticks.length).toBeGreaterThanOrEqual(3);
    const step = ticks[1] - ticks[0];
    expect([1, 2, 5].includes(step / Math.pow(10, Math.floor(Math.log10(step))))).toBe(true);
  });
  it("не падает на пустом диапазоне", () => {
    expect(niceTicks(5, 5)).toEqual([5]);
  });
});
