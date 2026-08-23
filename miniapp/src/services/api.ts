import Taro from '@tarojs/taro'

import { API_BASE, USER_ID } from '@/config'

interface RequestOptions {
  method?: keyof Taro.request.Method
  data?: Record<string, unknown> | unknown
  header?: Record<string, string>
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
  const { method = 'GET', data, header } = options
  const res = await Taro.request<T & ApiErrorBody>({
    url: `${API_BASE}${path}`,
    method,
    data,
    timeout: 10000,
    header: {
      'Content-Type': 'application/json',
      'X-User-Id': String(USER_ID),
      ...header,
    },
  })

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

export function formatDateLabel(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const m = d.getMonth() + 1
  const day = d.getDate()
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${m}月${day}日 ${hh}:${mm}`
}

export function formatDayHeader(iso: string): string {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return `${d.getMonth() + 1}月${d.getDate()}日 · ${weekdays[d.getDay()]}`
}
