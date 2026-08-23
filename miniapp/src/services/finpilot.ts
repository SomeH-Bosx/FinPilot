import { request } from '@/services/api'
import type {
  BucketSnapshot,
  DashboardSummary,
  EnumItem,
  IncomeCreatePayload,
  MonthlyAnalysisResponse,
  ParseAndApproveResponse,
  Transaction,
  TransactionListResponse,
} from '@/types/api'

export function fetchEnums() {
  return request<{ buckets: EnumItem[]; accounts: EnumItem[] }>('/v1/meta/enums')
}

export function fetchDashboardSummary(month?: string) {
  const q = month ? `?month=${month}` : ''
  return request<DashboardSummary>(`/v1/dashboard/summary${q}`)
}

export function fetchBucketSnapshot(month: string) {
  return request<BucketSnapshot>(`/v1/buckets/snapshot?month=${month}`)
}

export function fetchTransactions(params?: {
  limit?: number
  cursor?: number
  bucket?: string
  account?: string
}) {
  const search = new URLSearchParams()
  if (params?.limit) search.set('limit', String(params.limit))
  if (params?.cursor) search.set('cursor', String(params.cursor))
  if (params?.bucket) search.set('bucket', params.bucket)
  if (params?.account) search.set('account', params.account)
  const q = search.toString()
  return request<TransactionListResponse>(`/v1/transactions${q ? `?${q}` : ''}`)
}

export function parseAndApprove(text: string, heuristic = false) {
  return request<ParseAndApproveResponse>(
    `/v1/ai/parse-and-approve${heuristic ? '?heuristic=true' : ''}`,
    {
      method: 'POST',
      data: { text },
    },
  )
}

export function approveSpend(payload: {
  amount: number
  bucket: string
  occurred_at: string
  merchant?: string | null
  note?: string | null
}) {
  return request(`/v1/ai/approve-spend?skip_llm=true`, {
    method: 'POST',
    data: payload,
  })
}

export function createTransaction(payload: Record<string, unknown>) {
  return request<{ transaction: Transaction; bucket_snapshot: BucketSnapshot }>(
    '/v1/transactions',
    { method: 'POST', data: payload },
  )
}

export function deleteTransaction(id: number) {
  return request(`/v1/transactions/${id}`, { method: 'DELETE' })
}

export function createIncome(payload: IncomeCreatePayload) {
  return request<{ income: unknown; bucket_snapshot: BucketSnapshot }>(
    '/v1/incomes',
    { method: 'POST', data: payload },
  )
}

export function fetchMonthlyAnalysis(month: string, refresh = false) {
  const params = new URLSearchParams({ month })
  if (refresh) params.set('refresh', 'true')
  return request<MonthlyAnalysisResponse>(`/v1/analysis/monthly?${params}`)
}

export function refreshMonthlyAnalysis(month: string) {
  return request<MonthlyAnalysisResponse>('/v1/analysis/refresh', {
    method: 'POST',
    data: { month },
  })
}
