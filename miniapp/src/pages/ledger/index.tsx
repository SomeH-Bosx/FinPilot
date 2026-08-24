import { useCallback, useEffect, useMemo, useState } from 'react'
import { Picker, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'

import TxListItem from '@/components/TxListItem'
import { currentMonth, formatDayHeader, formatMoney, monthRange } from '@/services/api'
import { deleteTransaction, fetchEnums, fetchTransactions } from '@/services/finpilot'
import type { EnumItem, Transaction } from '@/types/api'

import './index.scss'

const ALL = ''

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
  const [items, setItems] = useState<Transaction[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [buckets, setBuckets] = useState<EnumItem[]>([])
  const [accounts, setAccounts] = useState<EnumItem[]>([])
  const [bucketIdx, setBucketIdx] = useState(0)
  const [accountIdx, setAccountIdx] = useState(0)

  const bucketFilter = bucketIdx === 0 ? ALL : buckets[bucketIdx - 1]?.code
  const accountFilter = accountIdx === 0 ? ALL : accounts[accountIdx - 1]?.code

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const month = currentMonth()
      const { from, to } = monthRange(month)
      const data = await fetchTransactions({
        limit: 50,
        date_from: from,
        date_to: to,
        bucket: bucketFilter || undefined,
        account: accountFilter || undefined,
      })
      setItems(data.items)
      setTotal(data.summary.expense_total)
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '加载失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }, [bucketFilter, accountFilter])

  useDidShow(() => {
    fetchEnums()
      .then((data) => {
        setBuckets(data.buckets)
        setAccounts(data.accounts)
      })
      .catch(() => {})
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
      <View className='page ledger'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  return (
    <View className='page ledger'>
      <View className='card head'>
        <Text className='section-title'>流水 · {currentMonth()}</Text>
        <Text className='muted'>筛选后支出 {formatMoney(total)}</Text>
      </View>

      <View className='card filters'>
        <Text className='section-title'>筛选</Text>
        <Text className='filter-hint'>点击右侧选项切换预算仓或支付账户，立即刷新流水</Text>
        <View className='filter-row'>
          <Text className='filter-label'>预算仓</Text>
          <Picker
            mode='selector'
            range={bucketLabels}
            value={bucketIdx}
            onChange={(e) => setBucketIdx(Number(e.detail.value))}
          >
            <View className='filter-picker'>
              {bucketLabels[bucketIdx]} ›
            </View>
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
            <View className='filter-picker'>
              {accountLabels[accountIdx]} ›
            </View>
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
          <Text className='empty'>暂无流水，去首页记一笔吧</Text>
        </View>
      )}
    </View>
  )
}
