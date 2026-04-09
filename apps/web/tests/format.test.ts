import { describe, expect, it } from "vitest";
import { formatPct, formatScore } from "@/lib/format";

describe("format helpers", () => {
  it("formats percentages with sign", () => {
    expect(formatPct(1.23)).toBe("+1.2%");
    expect(formatPct(-0.4)).toBe("-0.4%");
  });

  it("formats scores on a 100-point scale", () => {
    expect(formatScore(0.76)).toBe("76점");
  });
});
