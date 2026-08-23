import { useEffect, useMemo, useState } from 'react'
import { Button, Input, Picker, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import { currentMonth, formatMoney } from '@/services/api'
import { createIncome, fetchEnums } from '@/services/finpilot'
import type { AccountCode, BucketCode, EnumItem } from '@/types/api'

import './index.scss'

const DEFAULT_SPLITS: Record<BucketCode, string> = {
  daily_food: '3000',
  entertainment: '1000',
  shopping: '1500',
  education: '500',
  savings: '4000',
}

export default function IncomeAllocatePage() {
  const [amount, setAmount] = useState('10000')
  const [note, setNote] = useState('本月收入')
  const [accountIdx, setAccountIdx] = useState(2)
  const [accounts, setAccounts] = useState<EnumItem[]>([])
  const [buckets, setBuckets] = useState<EnumItem[]>([])
  const [allocations, setAllocations] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchEnums().then((data) => {
      setAccounts(data.accounts)
      setBuckets(data.buckets)
      const init: Record<string, string> = {}
      data.buckets.forEach((b) => {
        init[b.code] = DEFAULT_SPLITS[b.code as BucketCode] || '0'
      })
      setAllocations(init)
    })
  }, [])

  const incomeAmount = Number(amount) || 0
  const allocatedTotal = useMemo(
    () =>
      buckets.reduce((sum, b) => sum + (Number(allocations[b.code]) || 0), 0),
    [buckets, allocations],
  )
  const delta = Math.round((allocatedTotal - incomeAmount) * 100) / 100
  const balanced = incomeAmount > 0 && Math.abs(delta) < 0.001

  const month = currentMonth()
  const occurredAt = `${month}-01T09:00:00+08:00`

  const onSave = async () => {
    if (!balanced) {
      Taro.showToast({ title: '分仓合计须等于收入', icon: 'none' })
      return
    }
    setLoading(true)
    try {
      await createIncome({
        amount: incomeAmount,
        currency: 'CNY',
        account: (accounts[accountIdx]?.code || 'bank') as AccountCode,
        occurred_at: occurredAt,
        note,
        allocations: buckets.map((b) => ({
          bucket: b.code as BucketCode,
          amount: Number(allocations[b.code]) || 0,
        })),
      })
      Taro.showToast({ title: '分仓已保存', icon: 'success' })
      setTimeout(() => Taro.switchTab({ url: '/pages/buckets/index' }), 500)
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '保存失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <View className='page allocate'>
      <View className='card'>
        <Text className='section-title'>收入零基分仓 · {month}</Text>
        <Text className='label'>收入金额</Text>
        <Input
          className='field'
          type='digit'
          value={amount}
          onInput={(e) => setAmount(e.detail.value)}
        />
        <Picker
          mode='selector'
          range={accounts.map((a) => a.label)}
          value={accountIdx}
          onChange={(e) => setAccountIdx(Number(e.detail.value))}
        >
          <View className='picker-row'>
            入账账户：{accounts[accountIdx]?.label || '银行卡'}
          </View>
        </Picker>
        <Input
          className='field'
          placeholder='备注'
          value={note}
          onInput={(e) => setNote(e.detail.value)}
        />
      </View>

      <View className='card'>
        <Text className='section-title'>分配到预算仓</Text>
        {buckets.map((b) => (
          <View className='alloc-row' key={b.code}>
            <Text className='alloc-label'>{b.label}</Text>
            <Input
              className='alloc-input'
              type='digit'
              value={allocations[b.code] || ''}
              onInput={(e) =>
                setAllocations((prev) => ({
                  ...prev,
                  [b.code]: e.detail.value,
                }))
              }
            />
          </View>
        ))}
        <View className={`delta ${balanced ? 'ok' : 'bad'}`}>
          已分配 {formatMoney(allocatedTotal)} / {formatMoney(incomeAmount)}
          {balanced ? ' · 差额 0' : ` · 差额 ${delta > 0 ? '+' : ''}${delta.toFixed(2)}`}
        </View>
        <Button
          className='primary-btn'
          loading={loading}
          disabled={!balanced}
          onClick={onSave}
        >
          保存分仓
        </Button>
      </View>
    </View>
  )
}
