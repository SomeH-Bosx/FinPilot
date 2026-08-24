import { useEffect, useState } from 'react'
import { Button, Input, Picker, Text, View } from '@tarojs/components'
import Taro, { useRouter } from '@tarojs/taro'

import { fetchEnums, getTransaction, updateTransaction } from '@/services/finpilot'
import { emitDataChanged } from '@/hooks/useTabRefresh'
import type { AccountCode, BucketCode, EnumItem, Transaction } from '@/types/api'

import './index.scss'

export default function LedgerEditPage() {
  const router = useRouter()
  const txId = Number(router.params.id)

  const [tx, setTx] = useState<Transaction | null>(null)
  const [amount, setAmount] = useState('')
  const [merchant, setMerchant] = useState('')
  const [note, setNote] = useState('')
  const [occurredDate, setOccurredDate] = useState('')
  const [bucketIdx, setBucketIdx] = useState(0)
  const [accountIdx, setAccountIdx] = useState(0)
  const [buckets, setBuckets] = useState<EnumItem[]>([])
  const [accounts, setAccounts] = useState<EnumItem[]>([])
  const [loading, setLoading] = useState(false)
  const [pageLoading, setPageLoading] = useState(true)

  useEffect(() => {
    if (!txId) {
      Taro.showToast({ title: '无效流水', icon: 'none' })
      return
    }
    Promise.all([getTransaction(txId), fetchEnums()])
      .then(([data, enums]) => {
        setTx(data)
        setAmount(String(data.amount))
        setMerchant(data.merchant || '')
        setNote(data.note || '')
        setOccurredDate(data.occurred_at.slice(0, 10))
        setBuckets(enums.buckets)
        setAccounts(enums.accounts)
        const bIdx = enums.buckets.findIndex((b) => b.code === data.bucket)
        const aIdx = enums.accounts.findIndex((a) => a.code === data.account)
        setBucketIdx(bIdx >= 0 ? bIdx : 0)
        setAccountIdx(aIdx >= 0 ? aIdx : 0)
      })
      .catch((err) => {
        Taro.showToast({
          title: err instanceof Error ? err.message : '加载失败',
          icon: 'none',
        })
      })
      .finally(() => setPageLoading(false))
  }, [txId])

  const onSave = async () => {
    const value = Number(amount)
    if (!value || value <= 0) {
      Taro.showToast({ title: '请输入有效金额', icon: 'none' })
      return
    }
    if (!occurredDate) {
      Taro.showToast({ title: '请选择日期', icon: 'none' })
      return
    }
    const bucket = buckets[bucketIdx]?.code as BucketCode | undefined
    const account = accounts[accountIdx]?.code as AccountCode | undefined
    if (!bucket || !account) {
      Taro.showToast({ title: '请选择仓和账户', icon: 'none' })
      return
    }

    setLoading(true)
    try {
      await updateTransaction(txId, {
        amount: value,
        bucket,
        account,
        merchant: merchant.trim() || null,
        note: note.trim() || null,
        occurred_at: `${occurredDate}T12:00:00+08:00`,
      })
      emitDataChanged()
      Taro.showToast({ title: '已保存', icon: 'success' })
      setTimeout(() => Taro.navigateBack(), 400)
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '保存失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }

  if (pageLoading) {
    return (
      <View className='page'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  if (!tx) {
    return (
      <View className='page'>
        <Text className='empty'>流水不存在</Text>
      </View>
    )
  }

  return (
    <View className='page'>
      <View className='card form'>
        <Text className='section-title'>编辑流水 #{tx.id}</Text>

        <View className='field'>
          <Text className='label'>金额（元）</Text>
          <Input
            className='input'
            type='digit'
            value={amount}
            onInput={(e) => setAmount(e.detail.value)}
          />
        </View>

        <View className='field'>
          <Text className='label'>预算仓</Text>
          <Picker
            mode='selector'
            range={buckets.map((b) => b.label)}
            value={bucketIdx}
            onChange={(e) => setBucketIdx(Number(e.detail.value))}
          >
            <View className='picker'>{buckets[bucketIdx]?.label || '选择'}</View>
          </Picker>
        </View>

        <View className='field'>
          <Text className='label'>支付账户</Text>
          <Picker
            mode='selector'
            range={accounts.map((a) => a.label)}
            value={accountIdx}
            onChange={(e) => setAccountIdx(Number(e.detail.value))}
          >
            <View className='picker'>{accounts[accountIdx]?.label || '选择'}</View>
          </Picker>
        </View>

        <View className='field'>
          <Text className='label'>商户/摘要</Text>
          <Input
            className='input'
            value={merchant}
            onInput={(e) => setMerchant(e.detail.value)}
            placeholder='如：沙县、美团'
          />
        </View>

        <View className='field'>
          <Text className='label'>备注</Text>
          <Input
            className='input'
            value={note}
            onInput={(e) => setNote(e.detail.value)}
            placeholder='可选'
          />
        </View>

        <View className='field'>
          <Text className='label'>消费日期</Text>
          <Picker mode='date' value={occurredDate} onChange={(e) => setOccurredDate(e.detail.value)}>
            <View className='picker'>{occurredDate || '选择日期'}</View>
          </Picker>
        </View>

        <Button className='primary-btn' loading={loading} onClick={onSave}>
          保存修改
        </Button>
      </View>
    </View>
  )
}
