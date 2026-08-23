export type BucketCode =
  | 'daily_food'
  | 'entertainment'
  | 'shopping'
  | 'education'
  | 'savings'

export type AccountCode = 'wechat' | 'alipay' | 'bank' | 'cash'

export type ApprovalStatus = 'approve' | 'warn' | 'reject'

export interface EnumItem {
  code: string
  label: string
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

export interface BucketSnapshot {
  month: string
  income_total: number
  allocated_total: number
  zero_based_balanced: boolean
  buckets: BucketRow[]
}

export interface DashboardSummary {
  month: string
  zero_based_balanced: boolean
  income_total: number
  expense_total: number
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
