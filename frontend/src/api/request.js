// 支持代理模式（相对路径）或直连后端（VITE_API_BASE）
const apiBase = import.meta.env.VITE_API_BASE
const baseURL = apiBase
  ? `${String(apiBase).replace(/\/$/, '')}/api/v1`
  : '/api/v1'

const TOKEN_KEY = 'crossborder_token'

function extraAuthHeaders() {
  try {
    const t = (localStorage.getItem(TOKEN_KEY) || '').trim()
    return t ? { Authorization: `Bearer ${t}` } : {}
  } catch {
    return {}
  }
}

async function request(url, options = {}) {
  const path = url.startsWith('/') ? url : `/${url}`
  const fullURL = baseURL + path
  try {
    const res = await fetch(fullURL, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...extraAuthHeaders(),
        ...options.headers
      }
    })
    const text = await res.text()
    if (!res.ok) {
      let msg =
        res.status === 401
          ? '请先登录'
          : res.status === 404
            ? '接口不存在'
            : res.status === 500
              ? '服务器错误'
              : res.statusText || '请求失败'
      if (text) {
        try {
          const j = JSON.parse(text)
          if (j?.detail != null) {
            msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)
          }
        } catch {
          /* ignore */
        }
      }
      const err = new Error(msg)
      err.status = res.status
      throw err
    }
    return text ? JSON.parse(text) : null
  } catch (e) {
    if (e.name === 'TypeError' && e.message.includes('fetch')) {
      throw new Error('无法连接服务器，请确认后端已启动（端口 8000）')
    }
    throw e
  }
}

export const api = {
  get: (path) => request(path, { method: 'GET' }),
  post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) }),
  delete: (path) => request(path, { method: 'DELETE' })
}

/** 带 Bearer Token 的原始 fetch（用于二进制响应如 PNG） */
export function fetchWithAuth(path, options = {}) {
  const p = path.startsWith('/') ? path : `/${path}`
  const fullURL = baseURL + p
  const { headers: optHeaders, ...rest } = options
  return fetch(fullURL, {
    ...rest,
    headers: {
      ...extraAuthHeaders(),
      ...optHeaders
    }
  })
}

export async function checkHealth() {
  return api.get('/health')
}
