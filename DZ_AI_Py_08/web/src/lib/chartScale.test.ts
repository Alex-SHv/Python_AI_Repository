import { describe, expect, it } from "vitest";

import { computeDomain, linearScale, nearestIndex, timeTicks } from "./chartScale";

describe("computeDomain", () => {
  it("охватывает линии, полосы и маркеры и добавляет поля по Y", () => {
    const d = computeDomain([[{ t: 0, y: 10 }, { t: 10, y: 20 }]], [[{ t: 12, lo: 5, hi: 30 }]], [[{ t: -2, y: 15 }]])!;
    expect([d.tMin, d.tMax]).toEqual([-2, 12]);
    expect(d.yMin).toBeLessThan(5);
    expect(d.yMax).toBeGreaterThan(30);
  });
  it("возвращает null без данных", () => {
    expect(computeDomain([[]])).toBeNull();
  });
  it("не вырождается при одной точке", () => {
    const d = computeDomain([[{ t: 5, y: 7 }]])!;
    expect(d.tMax).toBeGreaterThan(d.tMin);
    expect(d.yMax).toBeGreaterThan(d.yMin);
  });
});

describe("linearScale", () => {
  it("переводит домен в диапазон, в том числе перевёрнутый", () => {
    expect(linearScale(0, 10, 0, 100)(5)).toBe(50);
    expect(linearScale(0, 10, 100, 0)(2.5)).toBe(75);
  });
});

describe("nearestIndex", () => {
  const times = [10, 20, 30, 50];
  it("находит ближайший элемент", () => {
    expect(nearestIndex(times, 0)).toBe(0);
    expect(nearestIndex(times, 24)).toBe(1);
    expect(nearestIndex(times, 26)).toBe(2);
    expect(nearestIndex(times, 41)).toBe(3);
    expect(nearestIndex(times, 999)).toBe(3);
  });
});

describe("timeTicks", () => {
  it("раскладывает метки равномерно, включая края", () => {
    expect(timeTicks(0, 100, 3)).toEqual([0, 50, 100]);
  });
});
