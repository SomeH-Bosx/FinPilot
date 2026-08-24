import { useCallback, useMemo, useRef, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import DonutChart, { donutColors } from '@/components/DonutChart'
import AuthTabPage from '@/components/AuthTabPage'
import { useTabRefresh } from '@/hooks/useTabRefresh'
import { currentMonth, formatMoney } from '@/services/api'
import { fetchMonthlyAnalysis, refreshMonthlyAnalysis } from '@/services/finpilot'
import type { MonthlyAnalysisResponse, MonthlyStats } from '@/types/api'

import './index.scss'

function remainingBudget(stats: MonthlyStats) {
  const pool = stats.savings_pool
  if (pool && pool.disposable_total > 0) {
    return pool.disposable_remaining
  }
  return stats.buckets.reduce((sum, b) => sum + (b.limit - b.spent), 0)
}

function savingsMobilizedLabel(stats: MonthlyStats) {
  const pool = stats.savings_pool
  if (pool?.savings_tapped) {
    return formatMoney(pool.savings_tapped_amount)
  }
  if (pool && pool.savings_locked > 0) {
    return '未动用'
  }
  const sav = stats.buckets.find((b) => b.bucket === 'savings')
  if (!sav || sav.limit <= 0) return '—'
  return sav.spent > 0 ? formatMoney(sav.spent) : '未动用'
}

export default function AnalysisPage() {
  const [data, setData] = useState<MonthlyAnalysisResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [loadError, setLoadError] = useState(false)
  const [animTick, setAnimTick] = useState(0)
  const hasData = useRef(false)

  const load = useCallback(async (refresh = false) => {
    if (refresh) setRefreshing(true)
    else if (!hasData.current) setLoading(true)
    setLoadError(false)
    try {
      const res = refresh
        ? await refreshMonthlyAnalysis(currentMonth())
        : await fetchMonthlyAnalysis(currentMonth())
      setData(res)
      hasData.current = true
      setAnimTick((t) => t + 1)
    } catch (err) {
      if (!refresh) setData(null)
      setLoadError(true)
      Taro.showToast({
        title: err instanceof Error ? err.message : '加载失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useTabRefresh(() => load(false))

  const goAllocate = () => {
    Taro.navigateTo({ url: '/pages/income/allocate/index' })
  }

  const goDetail = (bucket: string) => {
    Taro.navigateTo({
      url: `/pages/analysis/detail/index?bucket=${encodeURIComponent(bucket)}&month=${data?.month || currentMonth()}`,
    })
  }

  const nextMonthLabel = useMemo(() => {
    const m = data?.month || currentMonth()
    const [y, mo] = m.split('-').map(Number)
    const nm = mo === 12 ? 1 : mo + 1
    const ny = mo === 12 ? y + 1 : y
    return `${ny}-${String(nm).padStart(2, '0')}`
  }, [data?.month])

  const donutSlices = useMemo(() => {
    if (!data?.stats?.buckets?.length) return []
    const colors = donutColors(data.stats.buckets.length)
    return data.stats.buckets.map((b, i) => ({
      label: b.label,
      value: Math.max(0, b.spent),
      color: colors[i],
    }))
  }, [data])

  const nextMonthSlices = useMemo(() => {
    const rec = data?.analysis?.recommended_allocations
    if (!rec?.length || !data?.stats?.buckets?.length) return []
    const labelOf = (code: string) =>
      data.stats.buckets.find((b) => b.bucket === code)?.label || code
    const colors = donutColors(rec.length)
    return rec.map((r, i) => ({
      label: labelOf(r.bucket),
      value: Math.max(0, r.pct),
      color: colors[i],
      amount: r.amount_hint,
      pct: r.pct,
      bucket: r.bucket,
    }))
  }, [data])

  if (loading && !data) {
    return (
      <AuthTabPage className='page analysis'>
        <Text className='muted'>加载中…</Text>
      </AuthTabPage>
    )
  }

  if (!data && loadError) {
    return (
      <AuthTabPage className='page analysis'>
        <View className='card'>
          <Text className='section-title'>月度预算分析</Text>
          <Text className='muted empty-hint'>
            分析加载失败。请确认后端已启动，并勾选不校验合法域名后重试。
          </Text>
          <View className='primary-btn' onClick={() => load(false)}>
            重试
          </View>
        </View>
      </AuthTabPage>
    )
  }

  if (data?.empty_state === 'no_income') {
    return (
      <AuthTabPage className='page analysis'>
        <View className='card'>
          <Text className='section-title'>月度预算分析</Text>
          <Text className='muted empty-hint'>
            本月尚未登记收入。零基预算需要先分仓，才能做有意义的分析。
          </Text>
          <View className='primary-btn' onClick={goAllocate}>
            去登记收入并分仓
          </View>
        </View>
      </AuthTabPage>
    )
  }

  if (!data) return null

  const stats = data.stats
  const remaining = remainingBudget(stats)
  const savingsLabel = savingsMobilizedLabel(stats)
  const counts = stats.approval_counts
  const recoMap = Object.fromEntries(
    (data.analysis?.recommended_allocations || []).map((r) => [r.bucket, r]),
  )

  return (
    <AuthTabPage className='page analysis'>
      <View className='card dashboard'>
        <Text className='section-title'>数据看板 · {data.month}</Text>
        <View className='kpi-row' key={animTick}>
          <View className='kpi kpi-animate kpi-animate-1'>
            <Text className='kpi-label'>收入</Text>
            <Text className='kpi-value'>{formatMoney(stats.income_total)}</Text>
          </View>
          <View className='kpi kpi-animate kpi-animate-2'>
            <Text className='kpi-label'>支出</Text>
            <Text className='kpi-value'>{formatMoney(stats.expense_total)}</Text>
          </View>
          <View className='kpi kpi-animate kpi-animate-3'>
            <Text className='kpi-label'>{stats.savings_pool ? '可支配剩余' : '仓剩余'}</Text>
            <Text className='kpi-value'>{formatMoney(remaining)}</Text>
          </View>
          <View className='kpi kpi-animate kpi-animate-4'>
            <Text className='kpi-label'>储蓄动用</Text>
            <Text className='kpi-value'>{savingsLabel}</Text>
          </View>
        </View>

        <Text className='sub-title'>支出结构</Text>
        <DonutChart
          key={`main-${animTick}`}
          animate
          slices={donutSlices}
          centerTitle='本月支出'
          centerValue={formatMoney(stats.expense_total)}
        />

        {counts ? (
          <Text className='approval-line'>
            审批 通过 {counts.approve} · 预警 {counts.warn} · 拒绝 {counts.reject} ·
            强制 {counts.override}
          </Text>
        ) : null}

        {stats.top_expenses?.length ? (
          <View className='top-list'>
            <Text className='sub-title'>大额支出 Top</Text>
            {stats.top_expenses.slice(0, 3).map((t, i) => (
              <View className='top-row' key={`${t.merchant}-${i}`}>
                <Text className='top-name'>
                  {i + 1}. {t.merchant}
                </Text>
                <Text className='top-amt'>-{formatMoney(t.amount)}</Text>
              </View>
            ))}
          </View>
        ) : null}
      </View>

      {data.analysis?.summary ? (
        <View className='card'>
          <Text className='section-title'>本月摘要</Text>
          <Text className='summary-text'>{data.analysis.summary}</Text>
        </View>
      ) : null}

      <View className='card'>
        <Text className='section-title'>分仓分析与推荐</Text>
        <Text className='muted reco-hint'>点进各仓查看健康度与专项建议</Text>
        {stats.buckets.map((b) => {
          const reco = recoMap[b.bucket]
          const statusLabel =
            b.status === 'over'
              ? '❌ 超支'
              : b.status === 'warn'
                ? '⚠️ 预警'
                : '✅ 正常'
          return (
            <View
              className='cat-entry'
              key={b.bucket}
              hoverClass='cat-entry-hover'
              onClick={() => goDetail(b.bucket)}
            >
              <View className='cat-main'>
                <Text className='cat-name'>{b.label}</Text>
                <Text className='cat-meta'>
                  已用 {formatMoney(b.spent)} / {formatMoney(b.limit)} · {statusLabel}
                  {reco ? ` · 建议 ${reco.pct.toFixed(0)}%` : ''}
                </Text>
              </View>
              <Text className='cat-arrow'>详情 ›</Text>
            </View>
          )
        })}
      </View>

      {nextMonthSlices.length ? (
        <View className='card next-month'>
          <Text className='section-title'>下月分仓预览 · {nextMonthLabel}</Text>
          <Text className='muted reco-hint'>
            假设收入与本月相同（{formatMoney(stats.income_total)}），按推荐比例测算，不改动本月分仓
          </Text>
          <DonutChart
            slices={nextMonthSlices.map((s) => ({
              label: s.label,
              value: s.value,
              color: s.color,
            }))}
            centerTitle='推荐占比'
            centerValue='100%'
          />
          {nextMonthSlices.map((s) => (
            <View className='next-row' key={s.bucket}>
              <View className='next-main'>
                <View className='next-dot' style={{ background: s.color }} />
                <Text className='next-label'>{s.label}</Text>
              </View>
              <View className='next-values'>
                <Text className='next-pct'>{s.pct.toFixed(0)}%</Text>
                <Text className='next-amt'>{formatMoney(s.amount)}</Text>
              </View>
            </View>
          ))}
        </View>
      ) : null}

      <View
        className='ghost-btn'
        onClick={() => {
          if (!refreshing) load(true)
        }}
      >
        {refreshing ? '刷新中…' : '刷新分析'}
      </View>
      <Text className='meta muted'>
        {data.meta?.from_cache
          ? `来自缓存 · ${data.meta.generated_at || ''}`
          : data.meta?.provider === 'template'
            ? '规则模板文案'
            : `模型 · ${data.meta?.provider}/${data.meta?.model}`}
      </Text>
    </AuthTabPage>
  )
}
