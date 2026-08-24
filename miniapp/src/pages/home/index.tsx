import { useCallback, useRef, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import BucketProgress from '@/components/BucketProgress'
import AuthTabPage from '@/components/AuthTabPage'
import TxListItem from '@/components/TxListItem'
import { useTabRefresh } from '@/hooks/useTabRefresh'
import { currentMonth, formatMoney } from '@/services/api'
import { fetchDashboardSummary } from '@/services/finpilot'
import type { DashboardSummary, Transaction } from '@/types/api'

import './index.scss'

function remainingBudget(
  buckets: DashboardSummary['buckets'],
  pool?: DashboardSummary['savings_pool'],
) {
  if (pool && pool.disposable_total > 0) {
    return pool.disposable_remaining
  }
  return buckets.reduce((sum, bucket) => sum + bucket.remaining, 0)
}

function bucketStatusCounts(buckets: DashboardSummary['buckets']) {
  return buckets.reduce(
    (acc, bucket) => {
      if (bucket.status === 'over') acc.over += 1
      else if (bucket.status === 'warn') acc.warn += 1
      return acc
    },
    { over: 0, warn: 0 },
  )
}

export default function HomePage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(false)
  const hasData = useRef(false)

  const load = useCallback(async () => {
    setLoadError(false)
    if (!hasData.current) setLoading(true)
    try {
      const data = await fetchDashboardSummary(currentMonth())
      setSummary(data)
      hasData.current = true
    } catch (err) {
      setLoadError(true)
      Taro.showToast({
        title: err instanceof Error ? err.message : '加载失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }, [])

  useTabRefresh(load)

  const goSpend = () => {
    Taro.showLoading({ title: '打开中', mask: true })
    Taro.navigateTo({
      url: '/pages/spend/nl/index',
      complete: () => {
        Taro.hideLoading()
      },
      fail: (err) => {
        const msg = (err && err.errMsg) || '无法打开记账页'
        Taro.showModal({
          title: '无法打开记账页',
          content: msg,
          showCancel: false,
        })
      },
    })
  }

  const goLedger = () => {
    Taro.switchTab({ url: '/pages/ledger/index' })
  }

  const goTxEdit = (tx: Transaction) => {
    Taro.navigateTo({ url: `/pages/ledger/edit/index?id=${tx.id}` })
  }

  if (loading && !summary) {
    return (
      <AuthTabPage className='page home'>
        <Text className='muted'>加载中…</Text>
      </AuthTabPage>
    )
  }

  if (!summary && loadError) {
    return (
      <AuthTabPage className='page home'>
        <View className='card'>
          <Text className='section-title'>首页加载失败</Text>
          <Text className='muted empty-hint'>
            {loadError ? '请确认后端已启动且微信登录成功。' : '请确认后端已启动。'}
          </Text>
          <View className='primary-btn' onClick={load}>
            重试
          </View>
        </View>
      </AuthTabPage>
    )
  }

  const month = summary?.month || currentMonth()
  const hasIncome = (summary?.income_total || 0) > 0
  const buckets = summary?.buckets || []
  const pool = summary?.savings_pool
  const remaining = remainingBudget(buckets, pool)
  const { over: overCount, warn: warnCount } = bucketStatusCounts(buckets)
  const expenseRate =
    hasIncome && summary
      ? Math.round((summary.expense_total / summary.income_total) * 100)
      : null

  return (
    <AuthTabPage className='page home'>
      <View className='hero card'>
        <Text className='hero-label'>{month} · 本月支出</Text>
        <Text className='hero-amount'>{formatMoney(summary?.expense_total || 0)}</Text>
        <View className='stats-row'>
          <View className='stat'>
            <Text className='stat-label'>本月收入</Text>
            <Text className='stat-value'>{formatMoney(summary?.income_total || 0)}</Text>
          </View>
          <View className='stat'>
            <Text className='stat-label'>{pool ? '可支配剩余' : '预算剩余'}</Text>
            <Text className={`stat-value ${remaining < 0 ? 'danger' : ''}`}>
              {formatMoney(remaining)}
            </Text>
          </View>
          <View className='stat'>
            <Text className='stat-label'>超支仓</Text>
            <Text className={`stat-value ${overCount > 0 ? 'danger' : ''}`}>
              {overCount} 个
            </Text>
          </View>
        </View>
        {expenseRate != null ? (
          <Text className='hero-meta'>
            支出占收入 {expenseRate}%
            {pool && pool.savings_locked > 0
              ? ` · 储蓄锁定 ${formatMoney(pool.savings_locked)}`
              : ''}
            {pool?.savings_tapped
              ? ` · 已动用储蓄 ${formatMoney(pool.savings_tapped_amount)}`
              : ''}
            {warnCount > 0 ? ` · 预警仓 ${warnCount} 个` : ''}
          </Text>
        ) : (
          <Text
            className='hero-meta warn'
            onClick={() => Taro.navigateTo({ url: '/pages/income/allocate/index' })}
          >
            尚未登记本月收入，去零基分仓
          </Text>
        )}
      </View>

      <View className='card cta' hoverClass='cta-hover' onClick={goSpend}>
        <Text className='cta-title'>用一句话记一笔消费</Text>
        <Text className='cta-hint'>「午饭沙县 18」</Text>
        <View
          className='primary-btn cta-btn'
          hoverClass='cta-btn-hover'
          onClick={(e) => {
            e.stopPropagation()
            goSpend()
          }}
        >
          开始记账
        </View>
      </View>

      <View className='card'>
        <Text className='section-title'>预算仓剩余</Text>
        {pool && pool.savings_locked > 0 ? (
          <Text className='muted pool-hint'>
            储蓄 {formatMoney(pool.savings_locked)} 强制锁定，可支配{' '}
            {formatMoney(pool.disposable_total)}（已用 {formatMoney(pool.disposable_spent)}）
          </Text>
        ) : null}
        {summary?.buckets?.length ? (
          summary.buckets.map((b) => (
            <BucketProgress key={b.bucket} bucket={b} compact />
          ))
        ) : (
          <Text className='empty'>暂无分仓数据</Text>
        )}
      </View>

      <View className='card'>
        <View className='section-head'>
          <Text className='section-title'>最近 3 笔</Text>
          <Text className='link' onClick={goLedger}>
            查看全部
          </Text>
        </View>
        {summary?.recent?.length ? (
          summary.recent.map((tx) => (
            <TxListItem key={tx.id} tx={tx} onClick={() => goTxEdit(tx)} />
          ))
        ) : (
          <Text className='empty'>还没有消费记录</Text>
        )}
      </View>
    </AuthTabPage>
  )
}
