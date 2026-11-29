// "#FFAA00" + 0.5 -> "rgba(255, 170, 0, 0.5)"
export function rgba(hex, opacity) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${opacity})`;
}