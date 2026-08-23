import { useCallback, useMemo, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'

import TxListItem from '@/components/TxListItem'
import { formatDayHeader, formatMoney } from '@/services/api'
import { deleteTransaction, fetchTransactions } from '@/services/finpilot'
import type { Transaction } from '@/types/api'

import './index.scss'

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

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await fetchTransactions({ limit: 50 })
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
  }, [])

  useDidShow(() => {
    load()
  })

  const groups = useMemo(() => groupByDay(items), [items])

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
        <Text className='section-title'>流水</Text>
        <Text className='muted'>本月支出 {formatMoney(total)}</Text>
      </View>

      {groups.length ? (
        groups.map((group) => (
          <View className='card group' key={group.day}>
            <View className='group-head'>
              <Text className='day'>{group.header}</Text>
              <Text className='day-total'>¥{group.total.toFixed(2)}</Text>
            </View>
            {group.items.map((tx) => (
              <View
                key={tx.id}
                onLongPress={() => onDelete(tx)}
              >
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
