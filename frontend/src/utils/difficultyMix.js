/**
 * 与后端 difficulty_mix.allocate_integers_by_weights 一致：最大余额法。
 * @param {number} total
 * @param {number[]} weights 非负，长度任意；全 0 时按均匀处理
 * @returns {number[]}
 */
export function allocateBatchByWeights(total, weights) {
  const w = weights.map((x) => Math.max(0, Number(x) || 0))
  const k = w.length
  if (k === 0 || total < 0) return []
  let s = w.reduce((a, b) => a + b, 0)
  if (s <= 0) {
    s = k
    for (let i = 0; i < k; i++) w[i] = 1
  }
  const exact = w.map((wi) => (total * wi) / s)
  const floors = exact.map((x) => Math.floor(x))
  let rem = total - floors.reduce((a, b) => a + b, 0)
  const order = Array.from({ length: k }, (_, i) => i).sort(
    (i, j) => exact[j] - floors[j] - (exact[i] - floors[i])
  )
  for (let j = 0; j < rem; j++) floors[order[j]] += 1
  return floors
}

/**
 * 拖动某一档难度占比时，其余档位按「原占比比例」瓜分剩余，保证五项为整数且合计恒为 100。
 * @param {number[]} weights 当前五项（难度 1～5）
 * @param {number} index 被调整的档位 0～4
 * @param {number} newValue 该档新占比 0～100
 * @returns {number[]}
 */
export function redistributeWeightsOnChange(weights, index, newValue) {
  const n = weights.length
  const w = weights.map((x) => Math.max(0, Math.round(Number(x) || 0)))
  const idx = Math.max(0, Math.min(n - 1, index))
  let v = Math.max(0, Math.min(100, Math.round(Number(newValue) || 0)))
  const others = Array.from({ length: n }, (_, i) => i).filter((i) => i !== idx)
  const remaining = 100 - v
  const out = new Array(n).fill(0)
  out[idx] = v
  if (others.length === 0) return out
  if (remaining <= 0) {
    return out
  }
  const prevOthers = others.map((j) => w[j])
  const sumPrev = prevOthers.reduce((a, b) => a + b, 0)
  const sub =
    sumPrev <= 0
      ? allocateBatchByWeights(remaining, new Array(others.length).fill(1))
      : allocateBatchByWeights(remaining, prevOthers)
  others.forEach((j, k) => {
    out[j] = sub[k]
  })
  return out
}
