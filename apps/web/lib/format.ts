export function formatPct(value: number) {
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(1)}%`;
}

export function formatScore(value: number) {
  return `${Math.round(value * 100)}점`;
}

