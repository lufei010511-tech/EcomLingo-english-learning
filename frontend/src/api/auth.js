import { api } from './request'

export function sendAuthCode(email, intent) {
  return api.post('/auth/send-code', { email, intent })
}

export function registerWithEmail(body) {
  return api.post('/auth/register', body)
}

export function loginWithEmail(body) {
  return api.post('/auth/login', body)
}

export function loginWithPassword(body) {
  return api.post('/auth/login-password', body)
}

export function getAuthMe() {
  return api.get('/auth/me')
}
