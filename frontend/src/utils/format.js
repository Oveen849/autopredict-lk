// Small helpers for showing text and money nicely.

// 'WAGON R' -> 'Wagon R', 'HYBRID' -> 'Hybrid'. Short words and names with digits stay as they are.
export function pretty(text) {
  return String(text)
    .split(' ')
    .map((word) =>
      word.length <= 3 || /\d/.test(word) ? word : word[0] + word.slice(1).toLowerCase(),
    )
    .join(' ')
}

// 7680000 -> 'Rs. 7,680,000'
export function formatLKR(value) {
  return `Rs. ${Math.round(value).toLocaleString('en-US')}`
}

// 7680000 -> '76.8 lakhs'
export function formatLakhs(value) {
  return `${(value / 100000).toFixed(1)} lakhs`
}