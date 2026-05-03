/**
 * 听说录音：选择移动端更易回放/解码的编码，以及基于音频特征的启发式「相似度」得分。
 * 说明：非专业 ASR，用时长、能量、有效语音占比、过零率等与参考句长度的关系做综合估算，仅供参考。
 */

/** @returns {string} mime 或空串（由浏览器默认） */
export function getRecorderMimeType() {
  if (typeof MediaRecorder === 'undefined' || !MediaRecorder.isTypeSupported) return ''
  const candidates = [
    'audio/mp4',
    'audio/mp4;codecs=mp4a.40.2',
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/ogg;codecs=opus'
  ]
  for (const t of candidates) {
    if (MediaRecorder.isTypeSupported(t)) return t
  }
  return ''
}

/**
 * @param {Blob} blob
 * @param {string} referenceEnglish 参考英文句（用于估计合理朗读时长）
 * @returns {Promise<number>} 约 52～98 的整数分
 */
export async function scoreRecording(blob, referenceEnglish) {
  const text = (referenceEnglish || '').trim()
  const words = text ? text.split(/\s+/).filter(Boolean).length : 6
  const expectedLo = Math.max(0.9, words * 0.22)
  const expectedHi = Math.max(2.2, words * 0.52)
  const expectedMid = (expectedLo + expectedHi) / 2

  const fallback = () => {
    const implied = Math.max(0.8, Math.min(20, blob.size / 12000))
    const durFit =
      implied >= expectedLo && implied <= expectedHi
        ? 1
        : implied < expectedLo
          ? implied / expectedLo
          : Math.max(0.35, 1 - (implied - expectedHi) / (expectedHi + 3))
    const sizeOk = Math.min(1, blob.size / 4000)
    const combined = 0.55 * durFit + 0.45 * sizeOk
    return Math.round(Math.min(95, Math.max(55, 55 + combined * 38)))
  }

  try {
    const AC = window.AudioContext || window.webkitAudioContext
    if (!AC) return fallback()
    const ac = new AC()
    const arrayBuf = await blob.arrayBuffer()
    if (!arrayBuf.byteLength) {
      await ac.close().catch(() => {})
      return fallback()
    }
    let buf
    try {
      buf = await ac.decodeAudioData(arrayBuf.slice(0))
    } catch {
      await ac.close().catch(() => {})
      return fallback()
    }
    const duration = buf.duration
    if (!Number.isFinite(duration) || duration <= 0) {
      await ac.close().catch(() => {})
      return fallback()
    }

    const ch = buf.getChannelData(0)
    const n = ch.length
    let sumSq = 0
    for (let i = 0; i < n; i++) sumSq += ch[i] * ch[i]
    const rms = Math.sqrt(sumSq / n)

    const thr = Math.max(0.008, rms * 0.2)
    let active = 0
    let zc = 0
    for (let i = 0; i < n; i++) {
      if (Math.abs(ch[i]) > thr) active++
      if (i > 0 && ch[i] * ch[i - 1] < 0) zc++
    }
    const activeRatio = active / n
    const zcr = zc / n

    // 时长与参考句词数的匹配度（接近「跟读原句所需时间」）
    let durScore = 0
    if (duration >= expectedLo && duration <= expectedHi) durScore = 1
    else if (duration < expectedLo) durScore = Math.max(0.25, duration / expectedLo)
    else durScore = Math.max(0.3, 1 - (duration - expectedHi) / (expectedHi + Math.max(2, expectedMid)))

    const rmsScore = Math.min(1, rms / 0.075)

    const activeScore = activeRatio < 0.04 ? 0.35 : Math.min(1, activeRatio / 0.32)

    let zcrScore = 0.85
    if (zcr < 0.015) zcrScore = 0.55
    else if (zcr > 0.38) zcrScore = 0.65
    else {
      const ideal = 0.11
      zcrScore = 0.75 + 0.25 * Math.max(0, 1 - Math.abs(zcr - ideal) / ideal)
    }

    await ac.close().catch(() => {})

    const combined =
      0.36 * durScore + 0.24 * rmsScore + 0.22 * activeScore + 0.18 * zcrScore
    return Math.round(Math.min(98, Math.max(52, 52 + combined * 45)))
  } catch {
    return fallback()
  }
}
