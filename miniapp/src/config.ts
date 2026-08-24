export const API_BASE =
  typeof TARO_APP_API_BASE !== 'undefined'
    ? TARO_APP_API_BASE
    : 'http://127.0.0.1:8000'

/** When true, skip wx.login and use X-User-Id (simulator-only escape hatch). */
export const ALLOW_DEV_USER =
  typeof TARO_APP_ALLOW_DEV_USER !== 'undefined' &&
  TARO_APP_ALLOW_DEV_USER === 'true'

export const USER_ID = 1

export const BUCKET_COLORS: Record<string, string> = {
  daily_food: '#2f54eb',
  entertainment: '#eb2f96',
  shopping: '#fa8c16',
  education: '#13c2c2',
  savings: '#52c41a',
}

export const APPROVAL_COLORS: Record<string, string> = {
  approve: '#52c41a',
  warn: '#faad14',
  reject: '#ff4d4f',
}

export const APPROVAL_LABELS: Record<string, string> = {
  approve: '通过',
  warn: '预警',
  reject: '拒绝',
}

export const BUCKET_STATUS_LABELS: Record<string, string> = {
  ok: '✅ 正常',
  warn: '⚠️ 预警',
  over: '❌ 超支',
  unset: '未分配',
}

export const BUCKET_STATUS_COLORS: Record<string, string> = {
  ok: '#16a34a',
  warn: '#d97706',
  over: '#dc2626',
  unset: '#9ca3af',
}
