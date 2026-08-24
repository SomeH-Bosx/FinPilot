import { useCallback, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'

import BucketProgress from '@/components/BucketProgress'
import TxListItem from '@/components/TxListItem'
import { currentMonth, formatMoney } from '@/services/api'
import { fetchDashboardSummary } from '@/services/finpilot'
import type { DashboardSummary, Transaction } from '@/types/api'

import './index.scss'

export default function HomePage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setLoadError(false)
    try {
      const data = await fetchDashboardSummary(currentMonth())
      setSummary(data)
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

  useDidShow(() => {
    load()
  })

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
      <View className='page home'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  if (!summary && loadError) {
    return (
      <View className='page home'>
        <View className='card'>
          <Text className='section-title'>FinPilot</Text>
          <Text className='muted empty-hint'>首页加载失败，请确认后端已启动。</Text>
          <View className='primary-btn' onClick={load}>
            重试
          </View>
        </View>
      </View>
    )
  }

  const month = summary?.month || currentMonth()
  const hasIncome = (summary?.income_total || 0) > 0

  return (
    <View className='page home'>
      <View className='hero card'>
        <Text className='title'>FinPilot</Text>
        <Text className='subtitle'>
          {month} · 本月支出 {formatMoney(summary?.expense_total || 0)}
        </Text>
        {hasIncome ? (
          <Text className='zero-based ok'>
            已分仓 {formatMoney(summary?.income_total || 0)} ·{' '}
            {summary?.zero_based_balanced ? '已平衡' : '未平衡'}
          </Text>
        ) : (
          <Text
            className='zero-based warn'
            onClick={() => Taro.navigateTo({ url: '/pages/income/allocate/index' })}
          >
            尚未登记本月收入，请先零基分仓
          </Text>
        )}
      </View>

      <View className='card'>
        <Text className='section-title'>预算仓剩余</Text>
        {summary?.buckets?.length ? (
          summary.buckets.map((b) => (
            <BucketProgress key={b.bucket} bucket={b} compact />
          ))
        ) : (
          <Text className='empty'>暂无分仓数据</Text>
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
    </View>
  )
}
