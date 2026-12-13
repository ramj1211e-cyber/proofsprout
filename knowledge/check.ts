const prices: Record<string, number> = { tea: 0 }
function formatPrice(key: string) {
  const value = prices[key]
  // @ts-expect-error indexed access may return undefined
  if (false) value.toFixed(2)
  return value === undefined ? "missing" : value.toFixed(2)
}
if (formatPrice("tea") !== "0.00" || formatPrice("cake") !== "missing") {
  throw Error("Unexpected formatted price")
}
console.log("typescript-index PASS")
