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
    throw new Error('wx.login 未返回 code，请确认小程序 AppID 与开发者工具一致')
  }

  let res: Taro.request.SuccessCallbackResult<{
    token?: string
    ok?: boolean
    error?: { code?: string; message?: string }
  }>

  try {
    res = await Taro.request({
      url: `${API_BASE}/v1/auth/wechat`,
      method: 'POST',
      header: { 'Content-Type': 'application/json' },
      data: { code: loginRes.code },
      timeout: 15000,
    })
  } catch (err) {
    const hint =
      err instanceof Error && err.message
        ? err.message
        : '网络请求失败'
    throw new Error(
      `无法连接后端 ${API_BASE}：${hint}。请检查 dev.ts IP、后端是否启动、手机与电脑是否同一 WiFi`,
    )
  }

  if (res.statusCode >= 400 || !res.data?.token) {
    const body = res.data as { error?: { code?: string; message?: string } } | string
    const errObj = typeof body === 'object' && body?.error ? body.error : null
    const msg =
      errObj?.message ||
      (typeof body === 'string' ? body : null) ||
      `登录失败 (HTTP ${res.statusCode})`
    const code = errObj?.code ? ` [${errObj.code}]` : ''
    throw new Error(`${msg}${code}`)
  }

  Taro.setStorageSync(TOKEN_KEY, res.data.token)
}

export async function relogin(): Promise<void> {
  clearAuthToken()
  await ensureLogin()
}
