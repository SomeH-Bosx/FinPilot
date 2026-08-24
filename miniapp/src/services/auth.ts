import Taro from '@tarojs/taro'

import { API_BASE } from '@/config'

const TOKEN_KEY = 'finpilot_token'

interface LoginResponse {
  token: string
  user_id: number
  openid: string
}

export function getAuthToken(): string {
  return Taro.getStorageSync(TOKEN_KEY) || ''
}

export function clearAuthToken() {
  Taro.removeStorageSync(TOKEN_KEY)
}

export async function ensureLogin(): Promise<void> {
  if (getAuthToken()) return

  const loginRes = await Taro.login()
  if (!loginRes.code) {
    throw new Error('微信登录失败，请重试')
  }

  const res = await Taro.request<{
    token?: string
    error?: { message?: string }
  }>({
    url: `${API_BASE}/v1/auth/wechat`,
    method: 'POST',
    header: { 'Content-Type': 'application/json' },
    data: { code: loginRes.code },
    timeout: 15000,
  })

  if (res.statusCode >= 400 || !res.data?.token) {
    const msg = res.data?.error?.message || `登录失败 (${res.statusCode})`
    throw new Error(msg)
  }

  Taro.setStorageSync(TOKEN_KEY, res.data.token)
}

export async function relogin(): Promise<void> {
  clearAuthToken()
  await ensureLogin()
}
