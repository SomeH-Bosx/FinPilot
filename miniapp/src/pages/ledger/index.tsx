import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Picker, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import TxListItem from '@/components/TxListItem'
import AuthTabPage from '@/components/AuthTabPage'
import { emitDataChanged, useTabRefresh } from '@/hooks/useTabRefresh'
import { currentMonth, formatDayHeader, formatMoney } from '@/services/api'
import { deleteTransaction, fetchEnums, fetchTransactions } from '@/services/finpilot'
import type { EnumItem, Transaction } from '@/types/api'

import './index.scss'

const ALL = ''

function pad2(n: number) {
  return String(n).padStart(2, '0')
}

function todayStr() {
  const now = new Date()
  return `${now.getFullYear()}-${pad2(now.getMonth() + 1)}-${pad2(now.getDate())}`
}

function monthDayBounds(month: string): { start: string; end: string } {
  const [y, m] = month.split('-').map(Number)
  const last = new Date(y, m, 0).getDate()
  return {
    start: `${month}-01`,
    end: `${month}-${pad2(last)}`,
  }
}

/** Inclusive calendar day → exclusive next-day ISO for API. */
function dayStartIso(day: string) {
  return `${day}T00:00:00+08:00`
}

function dayEndExclusiveIso(day: string) {
  const [y, m, d] = day.split('-').map(Number)
  const next = new Date(y, m - 1, d + 1)
  return `${next.getFullYear()}-${pad2(next.getMonth() + 1)}-${pad2(next.getDate())}T00:00:00+08:00`
}

function formatDayShort(day: string) {
  const [, m, d] = day.split('-')
  return `${Number(m)}月${Number(d)}日`
}

function groupByDay(items: Transaction[]) {
  const map = new Map<string, Transaction[]>()
  for (const tx of items) {
    const key = tx.occurred_at.slice(0, 10)
    const list = map.get(key) || []
    list.push(tx)
    map.set(key, list)
  }
  return Array.from(map.entries()).map(([day, txs]) => ({
    day,
    header: formatDayHeader(txs[0].occurred_at),
    total: txs.reduce((sum, t) => sum + t.amount, 0),
    items: txs,
  }))
}

export default function LedgerPage() {
  const month = currentMonth()
  const defaults = useMemo(() => monthDayBounds(month), [month])

  const [items, setItems] = useState<Transaction[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [buckets, setBuckets] = useState<EnumItem[]>([])
  const [accounts, setAccounts] = useState<EnumItem[]>([])
  const [bucketIdx, setBucketIdx] = useState(0)
  const [accountIdx, setAccountIdx] = useState(0)
  const [startDate, setStartDate] = useState(defaults.start)
  const [endDate, setEndDate] = useState(defaults.end)
  const hasData = useRef(false)

  const bucketFilter = bucketIdx === 0 ? ALL : buckets[bucketIdx - 1]?.code
  const accountFilter = accountIdx === 0 ? ALL : accounts[accountIdx - 1]?.code

  const load = useCallback(async () => {
    if (startDate > endDate) {
      Taro.showToast({ title: '开始日期不能晚于结束日期', icon: 'none' })
      return
    }
    if (!hasData.current) setLoading(true)
    try {
      const data = await fetchTransactions({
        limit: 100,
        date_from: dayStartIso(startDate),
        date_to: dayEndExclusiveIso(endDate),
        bucket: bucketFilter || undefined,
        account: accountFilter || undefined,
      })
      setItems(data.items)
      setTotal(data.summary.expense_total)
      hasData.current = true
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '加载失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }, [bucketFilter, accountFilter, startDate, endDate])

  const loadEnums = useCallback(() => {
    fetchEnums()
      .then((data) => {
        setBuckets(data.buckets)
        setAccounts(data.accounts)
      })
      .catch(() => {})
  }, [])

  useTabRefresh(() => {
    loadEnums()
    return load()
  })

  useEffect(() => {
    load()
  }, [load])

  const bucketLabels = useMemo(
    () => ['全部预算仓', ...buckets.map((b) => b.label)],
    [buckets],
  )
  const accountLabels = useMemo(
    () => ['全部账户', ...accounts.map((a) => a.label)],
    [accounts],
  )

  const groups = useMemo(() => groupByDay(items), [items])

  const dateRangeLabel =
    startDate === endDate
      ? formatDayShort(startDate)
      : `${formatDayShort(startDate)} – ${formatDayShort(endDate)}`

  const today = todayStr()
  const isTodayPreset = startDate === endDate && startDate === today
  const isMonthPreset = startDate === defaults.start && endDate === defaults.end

  const resetToToday = () => {
    setStartDate(today)
    setEndDate(today)
  }

  const resetToMonth = () => {
    setStartDate(defaults.start)
    setEndDate(defaults.end)
  }

  const onEdit = (tx: Transaction) => {
    Taro.navigateTo({ url: `/pages/ledger/edit/index?id=${tx.id}` })
  }

  const onDelete = (tx: Transaction) => {
    Taro.showModal({
      title: '删除流水',
      content: `确认删除 ${tx.merchant || '该笔'} ${formatMoney(tx.amount)}？`,
      success: async (res) => {
        if (!res.confirm) return
        try {
          await deleteTransaction(tx.id)
          emitDataChanged()
          Taro.showToast({ title: '已删除', icon: 'success' })
          load()
        } catch (err) {
          Taro.showToast({
            title: err instanceof Error ? err.message : '删除失败',
            icon: 'none',
          })
        }
      },
    })
  }

  const onItemTap = (tx: Transaction) => {
    Taro.showActionSheet({
      itemList: ['编辑', '删除'],
      success: (res) => {
        if (res.tapIndex === 0) onEdit(tx)
        if (res.tapIndex === 1) onDelete(tx)
      },
    })
  }

  if (loading && !items.length) {
    return (
      <AuthTabPage className='page ledger'>
        <Text className='muted'>加载中…</Text>
      </AuthTabPage>
    )
  }

  return (
    <AuthTabPage className='page ledger'>
      <View className='card head'>
        <Text className='section-title'>流水 · {dateRangeLabel}</Text>
        <Text className='muted'>筛选后支出 {formatMoney(total)}</Text>
      </View>

      <View className='card filters'>
        <View className='section-head'>
          <Text className='section-title'>筛选</Text>
          <View className='filter-presets'>
            <View
              className={`filter-preset ${isTodayPreset ? 'active' : ''}`}
              onClick={resetToToday}
            >
              当天
            </View>
            <View
              className={`filter-preset ${isMonthPreset ? 'active' : ''}`}
              onClick={resetToMonth}
            >
              本月
            </View>
          </View>
        </View>
        <Text className='filter-hint'>
          按日选择起止日期，并可切换预算仓 / 支付账户，立即刷新
        </Text>

        <View className='filter-row'>
          <Text className='filter-label'>开始日期</Text>
          <Picker
            mode='date'
            value={startDate}
            end={endDate}
            onChange={(e) => setStartDate(e.detail.value)}
          >
            <View className='filter-picker'>{startDate} ›</View>
          </Picker>
        </View>
        <View className='filter-row'>
          <Text className='filter-label'>结束日期</Text>
          <Picker
            mode='date'
            value={endDate}
            start={startDate}
            onChange={(e) => setEndDate(e.detail.value)}
          >
            <View className='filter-picker'>{endDate} ›</View>
          </Picker>
        </View>
        <View className='filter-row'>
          <Text className='filter-label'>预算仓</Text>
          <Picker
            mode='selector'
            range={bucketLabels}
            value={bucketIdx}
            onChange={(e) => setBucketIdx(Number(e.detail.value))}
          >
            <View className='filter-picker'>{bucketLabels[bucketIdx]} ›</View>
          </Picker>
        </View>
        <View className='filter-row'>
          <Text className='filter-label'>支付账户</Text>
          <Picker
            mode='selector'
            range={accountLabels}
            value={accountIdx}
            onChange={(e) => setAccountIdx(Number(e.detail.value))}
          >
            <View className='filter-picker'>{accountLabels[accountIdx]} ›</View>
          </Picker>
        </View>
      </View>

      {groups.length ? (
        groups.map((group) => (
          <View className='card group' key={group.day}>
            <View className='group-head'>
              <Text className='day'>{group.header}</Text>
              <Text className='day-total'>¥{group.total.toFixed(2)}</Text>
            </View>
            {group.items.map((tx) => (
              <View key={tx.id} onClick={() => onItemTap(tx)}>
                <TxListItem tx={tx} />
              </View>
            ))}
          </View>
        ))
      ) : (
        <View className='card'>
          <Text className='empty'>该条件下暂无流水</Text>
        </View>
      )}
    </AuthTabPage>
  )
}
