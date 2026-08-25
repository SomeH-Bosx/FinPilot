import Taro from '@tarojs/taro'

import { ALLOW_DEV_USER, API_BASE, USER_ID } from '@/config'
import { getAuthToken, relogin } from '@/services/auth'
import { waitForAuthReady } from '@/services/authSession'

interface RequestOptions {
  method?: keyof Taro.request.Method
  data?: Record<string, unknown> | unknown
  header?: Record<string, string>
  /** ms; default 10s. AI/Ollama calls should use ~120s. */
  timeout?: number
}

interface ApiErrorBody {
  ok?: boolean
  error?: {
    code?: string
    message?: string
    details?: Record<string, unknown>
  }
}

export class ApiError extends Error {
  code?: string
  details?: Record<string, unknown>

  constructor(message: string, code?: string, details?: Record<string, unknown>) {
    super(message)
    this.code = code
    this.details = details
  }
}

export async function request<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { method = 'GET', data, header, timeout = 10000 } = options

  if (!ALLOW_DEV_USER) {
    await waitForAuthReady()
  }

  const buildHeaders = (): Record<string, string> => {
    const token = getAuthToken()
    const base: Record<string, string> = {
      'Content-Type': 'application/json',
      ...header,
    }
    if (token) {
      base.Authorization = `Bearer ${token}`
    } else if (ALLOW_DEV_USER) {
      base['X-User-Id'] = String(USER_ID)
    } else {
      throw new ApiError('请先完成微信登录', 'LOGIN_REQUIRED')
    }
    return base
  }

  const doRequest = () =>
    Taro.request<T & ApiErrorBody>({
      url: `${API_BASE}${path}`,
      method,
      data,
      timeout,
      header: buildHeaders(),
    })

  let res = await doRequest()

  if (res.statusCode === 401 && getAuthToken()) {
    await relogin()
    res = await doRequest()
  }

  if (res.statusCode >= 400) {
    const body = res.data as ApiErrorBody
    throw new ApiError(
      body.error?.message || `请求失败 (${res.statusCode})`,
      body.error?.code,
      body.error?.details,
    )
  }

  return res.data as T
}

export function currentMonth(): string {
  const now = new Date()
  const y = now.getFullYear()
  const m = String(now.getMonth() + 1).padStart(2, '0')
  return `${y}-${m}`
}

export function formatMoney(value: number): string {
  return `¥${value.toFixed(2)}`
}

export function monthRange(month: string): { from: string; to: string } {
  const [y, m] = month.split('-').map(Number)
  const nextM = m === 12 ? 1 : m + 1
  const nextY = m === 12 ? y + 1 : y
  return {
    from: `${month}-01T00:00:00+08:00`,
    to: `${nextY}-${String(nextM).padStart(2, '0')}-01T00:00:00+08:00`,
  }
}

export function clientReferenceNow(): string {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}+08:00`
  )
}

export function occurredAtToParts(iso: string): { date: string; time: string } {
  const m = iso.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})/)
  if (m) {
    return { date: m[1], time: `${m[2]}:${m[3]}` }
  }
  const d = new Date(iso)
  if (!Number.isNaN(d.getTime())) {
    const pad = (n: number) => String(n).padStart(2, '0')
    return {
      date: `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
      time: `${pad(d.getHours())}:${pad(d.getMinutes())}`,
    }
  }
  const now = clientReferenceNow()
  return occurredAtToParts(now)
}

export function partsToOccurredAt(date: string, time: string): string {
  const [hh = '12', mm = '00'] = time.split(':')
  return `${date}T${hh.padStart(2, '0')}:${mm.padStart(2, '0')}:00+08:00`
}

export function formatOccurredAtLabel(iso: string): string {
  const { date, time } = occurredAtToParts(iso)
  const [y, m, d] = date.split('-').map(Number)
  const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  const wd = weekdays[new Date(y, m - 1, d).getDay()]
  return `${m}月${d}日 ${wd} ${time}`
}

export function shiftDate(date: string, days: number): string {
  const [y, m, d] = date.split('-').map(Number)
  const dt = new Date(y, m - 1, d)
  dt.setDate(dt.getDate() + days)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`
}

export function todayDateString(): string {
  return occurredAtToParts(clientReferenceNow()).date
}

export function formatDateLabel(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const m = d.getMonth() + 1
  const day = d.getDate()
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${m}月${day}日 ${hh}:${mm}`
}

/** Time only, e.g. 14:30 — for ledger list rows. */
export function formatTimeLabel(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${hh}:${mm}`
}

export function formatDayHeader(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return `${d.getMonth() + 1}月${d.getDate()}日 · ${weekdays[d.getDay()]}`
}
