import { api } from './request'

const TOKEN_KEY = 'crossborder_token'

export function getAdminUserLearningProgress(skip = 0, limit = 30) {
  return api.get(`/admin/users/learning-progress?skip=${skip}&limit=${limit}`)
}

/** 下载学习进度 Excel（全量用户，需管理员；走 blob，不用 api.get） */
export async function downloadAdminLearningProgressExcel() {
  const apiBase = import.meta.env.VITE_API_BASE
  const baseURL = apiBase
    ? `${String(apiBase).replace(/\/$/, '')}/api/v1`
    : '/api/v1'
  const fullURL = `${baseURL}/admin/users/learning-progress/export`
  let auth = {}
  try {
    const t = (localStorage.getItem(TOKEN_KEY) || '').trim()
    if (t) auth = { Authorization: `Bearer ${t}` }
  } catch {
    /* ignore */
  }
  const res = await fetch(fullURL, {
    method: 'GET',
    headers: auth
  })
  if (!res.ok) {
    let msg =
      res.status === 401
        ? '请先登录'
        : res.status === 403
          ? '无权限导出'
          : res.status === 404
            ? '接口不存在'
            : `导出失败 (${res.status})`
    try {
      const text = await res.text()
      if (text) {
        const j = JSON.parse(text)
        if (j?.detail != null) {
          msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)
        }
      }
    } catch {
      /* ignore */
    }
    throw new Error(msg)
  }
  const blob = await res.blob()
  const cd = res.headers.get('Content-Disposition') || ''
  let filename = 'learning_progress_export.xlsx'
  const m = /filename\*=UTF-8''([^;\s]+)/i.exec(cd)
  if (m) {
    try {
      filename = decodeURIComponent(m[1])
    } catch {
      filename = m[1]
    }
  } else {
    const m2 = /filename="([^"]+)"/i.exec(cd)
    if (m2) filename = m2[1]
  }
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.rel = 'noopener'
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

/** 最近 N 天学习趋势：userId 为空为全站，否则指定用户 */
export function getAdminLearningTrends(days = 14, userId = null) {
  let q = `days=${days}`
  if (userId != null && userId !== '' && userId !== 'site') {
    q += `&user_id=${encodeURIComponent(userId)}`
  }
  return api.get(`/admin/users/learning-trends?${q}`)
}

export function getAdminUserPicker(limit = 300) {
  return api.get(`/admin/users/picker?limit=${limit}`)
}

export function getAdminLearningAnalytics() {
  return api.get('/admin/users/learning-analytics')
}
