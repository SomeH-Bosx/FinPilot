export type BucketCode = string

export type AccountCode = 'wechat' | 'alipay' | 'bank' | 'cash'

export type ApprovalStatus = 'approve' | 'warn' | 'reject'

export interface EnumItem {
  code: string
  label: string
  is_system?: boolean
  is_active?: boolean
}

export interface BucketCatalogItem {
  code: string
  label: string
  name_zh: string
  sort_order: number
  is_system: boolean
  is_active: boolean
  keywords: string[]
}

export interface BucketRow {
  bucket: BucketCode
  label: string
  limit: number
  spent: number
  remaining: number
  ratio: number
  status: string
}

export interface SavingsPool {
  savings_locked: number
  disposable_total: number
  disposable_spent: number
  disposable_remaining: number
  savings_tapped: boolean
  savings_tapped_amount: number
  savings_spent: number
}

export interface BucketSnapshot {
  month: string
  income_total: number
  allocated_total: number
  zero_based_balanced: boolean
  savings_pool?: SavingsPool | null
  buckets: BucketRow[]
}

export interface DashboardSummary {
  month: string
  zero_based_balanced: boolean
  income_total: number
  expense_total: number
  savings_pool?: SavingsPool | null
  buckets: BucketRow[]
  recent: Transaction[]
}

export interface Transaction {
  id: number
  type: string
  amount: number
  currency: string
  bucket: BucketCode
  bucket_label: string
  account: AccountCode
  account_label: string
  merchant?: string | null
  note?: string | null
  raw_text?: string | null
  occurred_at: string
  confidence?: number | null
  source: string
  approval_status: ApprovalStatus
  approval_reason?: string | null
  remaining_before?: number | null
  override: boolean
  created_at: string
}

export interface ParseResult {
  amount: number | null
  currency: string
  bucket: BucketCode | null
  account: AccountCode | null
  merchant?: string | null
  note?: string | null
  occurred_at: string
  confidence: number
  needs_clarification: boolean
  clarify_question?: string | null
  raw_text: string
}

export interface ApprovalResult {
  status: ApprovalStatus
  bucket: BucketCode
  bucket_label: string
  limit: number
  spent: number
  remaining_before: number
  remaining_after_if_posted: number
  reason: string
  suggestion?: string | null
  rule_version: string
  month: string
}

export interface ParseAndApproveResponse {
  route: 'expense' | 'income'
  parse?: ParseResult
  display?: {
    bucket_label?: string | null
    account_label?: string | null
    occurred_at_label?: string
  }
  approval?: ApprovalResult
  message?: string
  hint_amount?: number | null
  parse_source?: string
}

export interface TransactionListResponse {
  items: Transaction[]
  next_cursor: number | null
  summary: { expense_total: number }
}

export interface TransactionPatchPayload {
  amount?: number
  bucket?: BucketCode
  account?: AccountCode
  occurred_at?: string
  merchant?: string | null
  note?: string | null
}

export interface IncomeAllocation {
  bucket: BucketCode
  amount: number
}

export interface IncomeCreatePayload {
  amount: number
  currency: 'CNY'
  account?: AccountCode | null
  occurred_at: string
  note?: string | null
  allocations: IncomeAllocation[]
}

export interface IncomeItem {
  id: number
  amount: number
  currency: string
  account?: AccountCode | null
  account_label?: string | null
  occurred_at: string
  note?: string | null
  allocations: IncomeAllocation[]
  created_at: string
  updated_at: string
}

export interface ApprovalCounts {
  approve: number
  warn: number
  reject: number
  override: number
}

export interface MonthlyStatsBucket {
  bucket: BucketCode
  label: string
  limit: number
  spent: number
  ratio: number
  status: string
}

export interface MonthlyStats {
  income_total: number
  allocated_total: number
  zero_based_balanced: boolean
  expense_total: number
  savings_pool?: SavingsPool | null
  buckets: MonthlyStatsBucket[]
  approval_counts: ApprovalCounts
  top_expenses: Array<{ bucket: string; merchant: string; amount: number }>
}

export interface MonthlyAnalysisAction {
  title: string
  body: string
  priority: number
  bucket: BucketCode
  action_type: string
}

export interface RecommendedAllocation {
  bucket: BucketCode
  pct: number
  amount_hint: number
  spend_share_pct: number
  rationale: string
}

export interface MonthlyAnalysis {
  summary: string
  bucket_tags: Array<{ bucket: BucketCode; tag: string }>
  actions: MonthlyAnalysisAction[]
  recommended_allocations?: RecommendedAllocation[]
}

export interface MonthlyAnalysisResponse {
  month: string
  stats: MonthlyStats
  analysis: MonthlyAnalysis | null
  empty_state?: string
  meta: {
    from_cache: boolean
    provider: string | null
    model: string | null
    generated_at: string | null
  }
}
