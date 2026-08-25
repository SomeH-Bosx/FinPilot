import { clientReferenceNow, request } from '@/services/api'
import type {
  BucketCatalogItem,
  BucketSnapshot,
  DashboardSummary,
  EnumItem,
  IncomeCreatePayload,
  IncomeItem,
  MonthlyAnalysisResponse,
  ParseAndApproveResponse,
  Transaction,
  TransactionListResponse,
  TransactionPatchPayload,
} from '@/types/api'

export function fetchEnums() {
  return request<{ buckets: EnumItem[]; accounts: EnumItem[] }>('/v1/meta/enums')
}

export function listBuckets(includeInactive = false) {
  const q = includeInactive ? '?include_inactive=true' : ''
  return request<{ items: BucketCatalogItem[] }>(`/v1/buckets${q}`)
}

export function createBucket(payload: {
  name_zh: string
  code?: string
  sort_order?: number
  keywords?: string[]
}) {
  return request<BucketCatalogItem>('/v1/buckets', {
    method: 'POST',
    data: payload,
  })
}

export function updateBucket(
  code: string,
  payload: {
    name_zh?: string
    sort_order?: number
    keywords?: string[]
    is_active?: boolean
  },
) {
  return request<BucketCatalogItem>(`/v1/buckets/${code}`, {
    method: 'PATCH',
    data: payload,
  })
}

export function deleteBucket(code: string) {
  return request<{ action: string; bucket: BucketCatalogItem }>(
    `/v1/buckets/${code}`,
    { method: 'DELETE' },
  )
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
  date_from?: string
  date_to?: string
}) {
  const search = new URLSearchParams()
  if (params?.limit) search.set('limit', String(params.limit))
  if (params?.cursor) search.set('cursor', String(params.cursor))
  if (params?.bucket) search.set('bucket', params.bucket)
  if (params?.account) search.set('account', params.account)
  if (params?.date_from) search.set('date_from', params.date_from)
  if (params?.date_to) search.set('date_to', params.date_to)
  const q = search.toString()
  return request<TransactionListResponse>(`/v1/transactions${q ? `?${q}` : ''}`)
}

export function parseAndApprove(text: string, heuristic = false) {
  return request<ParseAndApproveResponse>(
    `/v1/ai/parse-and-approve${heuristic ? '?heuristic=true' : ''}`,
    {
      method: 'POST',
      data: { text, reference_now: clientReferenceNow() },
      timeout: 55000,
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
    timeout: 30000,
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

export function getTransaction(id: number) {
  return request<Transaction>(`/v1/transactions/${id}`)
}

export function updateTransaction(id: number, payload: TransactionPatchPayload) {
  return request<Transaction>(`/v1/transactions/${id}`, {
    method: 'PATCH',
    data: payload,
  })
}

export function createIncome(payload: IncomeCreatePayload) {
  return request<{ income: IncomeItem; bucket_snapshot: BucketSnapshot }>(
    '/v1/incomes',
    { method: 'POST', data: payload },
  )
}

export function listIncomes(month: string) {
  return request<{ items: IncomeItem[] }>(`/v1/incomes?month=${month}`)
}

export function updateIncome(id: number, payload: IncomeCreatePayload) {
  return request<{ income: IncomeItem; bucket_snapshot: BucketSnapshot }>(
    `/v1/incomes/${id}`,
    { method: 'PUT', data: payload },
  )
}

export function fetchMonthlyAnalysis(month: string, refresh = false) {
  const params = new URLSearchParams({ month })
  if (refresh) params.set('refresh', 'true')
  params.set('skip_llm', 'true')
  return request<MonthlyAnalysisResponse>(`/v1/analysis/monthly?${params}`, {
    timeout: 15000,
  })
}

export function refreshMonthlyAnalysis(month: string) {
  return request<MonthlyAnalysisResponse>('/v1/analysis/refresh', {
    method: 'POST',
    data: { month },
    timeout: 20000,
  })
}
