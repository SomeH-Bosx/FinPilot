import { useEffect, useMemo, useState } from 'react'
import {
  Button,
  Checkbox,
  Input,
  Picker,
  Text,
  Textarea,
  View,
} from '@tarojs/components'
import Taro from '@tarojs/taro'

import ApprovalBanner from '@/components/ApprovalBanner'
import { APPROVAL_LABELS } from '@/config'
import { emitDataChanged } from '@/hooks/useTabRefresh'
import {
  approveSpend,
  createTransaction,
  fetchEnums,
  parseAndApprove,
} from '@/services/finpilot'
import {
  clientReferenceNow,
  formatOccurredAtLabel,
  occurredAtToParts,
  partsToOccurredAt,
  shiftDate,
  todayDateString,
} from '@/services/api'

import type {
  AccountCode,
  ApprovalResult,
  ApprovalStatus,
  BucketCode,
  EnumItem,
  ParseResult,
} from '@/types/api'

import './index.scss'

const TIME_QUICK = ['08:00', '12:00', '19:00', '22:00']

type Step = 'input' | 'confirm' | 'manual'

export default function SpendNlPage() {
  const [step, setStep] = useState<Step>('input')
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [parse, setParse] = useState<ParseResult | null>(null)
  const [approval, setApproval] = useState<ApprovalResult | null>(null)
  const [override, setOverride] = useState(false)
  const [buckets, setBuckets] = useState<EnumItem[]>([])
  const [accounts, setAccounts] = useState<EnumItem[]>([])

  const [manualAmount, setManualAmount] = useState('')
  const [manualMerchant, setManualMerchant] = useState('')
  const [manualNote, setManualNote] = useState('')
  const [manualBucketIdx, setManualBucketIdx] = useState(0)
  const [manualAccountIdx, setManualAccountIdx] = useState(0)
  const [manualOccurredDate, setManualOccurredDate] = useState(todayDateString())
  const [manualOccurredTime, setManualOccurredTime] = useState(
    () => occurredAtToParts(clientReferenceNow()).time,
  )

  useEffect(() => {
    fetchEnums()
      .then((data) => {
        setBuckets(data.buckets)
        setAccounts(data.accounts)
      })
      .catch(() => {})
  }, [])

  const bucketCodes = useMemo(
    () => buckets.map((b) => b.code as BucketCode),
    [buckets],
  )
  const accountCodes = useMemo(
    () => accounts.map((a) => a.code as AccountCode),
    [accounts],
  )

  const selectedBucket = parse?.bucket || bucketCodes[manualBucketIdx] || 'daily_food'
  const selectedAccount =
    parse?.account || accountCodes[manualAccountIdx] || 'wechat'

  const applyOccurredAt = async (
    nextParse: ParseResult,
    occurredAt: string,
  ): Promise<ParseResult | null> => {
    if (!nextParse.amount || !nextParse.bucket) return null
    const updated = { ...nextParse, occurred_at: occurredAt }
    const res = await approveSpend({
      amount: nextParse.amount,
      bucket: nextParse.bucket,
      occurred_at: occurredAt,
      merchant: nextParse.merchant,
      note: nextParse.note,
    })
    setParse(updated)
    setApproval(res as ApprovalResult)
    return updated
  }

  const updateOccurred = async (occurredAt: string) => {
    if (!parse?.amount || !parse.bucket) return
    setLoading(true)
    try {
      const parts = occurredAtToParts(occurredAt)
      setManualOccurredDate(parts.date)
      setManualOccurredTime(parts.time)
      await applyOccurredAt(parse, occurredAt)
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '更新消费时间失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }

  const onParse = async (heuristic = false) => {
    if (!text.trim()) {
      Taro.showToast({ title: '请输入消费描述', icon: 'none' })
      return
    }
    setLoading(true)
    Taro.showLoading({
      title: heuristic ? '规则解析中…' : 'AI 解析中（约数十秒）',
      mask: true,
    })
    try {
      const res = await parseAndApprove(text.trim(), heuristic)
      if (res.route === 'income') {
        Taro.hideLoading()
        Taro.showModal({
          title: '检测到收入',
          content: res.message || '请前往预算仓进行零基分仓',
          showCancel: false,
          success: () => Taro.navigateTo({ url: '/pages/income/allocate/index' }),
        })
        return
      }
      if (!res.parse) {
        throw new Error('解析失败')
      }
      if (res.parse.needs_clarification) {
        Taro.hideLoading()
        Taro.showModal({
          title: '需要补充信息',
          content: res.parse.clarify_question || '请补充金额或预算仓',
          showCancel: false,
        })
        setParse(res.parse)
        setStep('manual')
        setManualAmount(res.parse.amount ? String(res.parse.amount) : '')
        setManualMerchant(res.parse.merchant || '')
        setManualNote(res.parse.note || '')
        const parts = occurredAtToParts(res.parse.occurred_at)
        setManualOccurredDate(parts.date)
        setManualOccurredTime(parts.time)
        return
      }
      setParse(res.parse)
      setApproval(res.approval || null)
      setOverride(false)
      const parts = occurredAtToParts(res.parse.occurred_at)
      setManualOccurredDate(parts.date)
      setManualOccurredTime(parts.time)
      setStep('confirm')
    } catch {
      Taro.showToast({ title: '解析失败，请手工填写', icon: 'none' })
      setManualAmount('')
      setManualMerchant(text.trim())
      setManualNote('')
      const nowParts = occurredAtToParts(clientReferenceNow())
      setManualOccurredDate(nowParts.date)
      setManualOccurredTime(nowParts.time)
      setStep('manual')
    } finally {
      Taro.hideLoading()
      setLoading(false)
    }
  }

  const refreshApproval = async (
    amount: number,
    bucket: BucketCode,
    occurredAt: string,
    merchant?: string | null,
    note?: string | null,
  ) => {
    const res = await approveSpend({
      amount,
      bucket,
      occurred_at: occurredAt,
      merchant,
      note,
    })
    setApproval(res as ApprovalResult)
  }

  const onManualSubmit = async () => {
    const amount = Number(manualAmount)
    if (!amount || amount <= 0) {
      Taro.showToast({ title: '请输入有效金额', icon: 'none' })
      return
    }
    const bucket = bucketCodes[manualBucketIdx] || 'daily_food'
    const account = accountCodes[manualAccountIdx] || 'wechat'
    const occurredAt = partsToOccurredAt(manualOccurredDate, manualOccurredTime)
    const merchant = manualMerchant.trim() || null
    const note = manualNote.trim() || null
    const draft: ParseResult = {
      amount,
      currency: 'CNY',
      bucket,
      account,
      merchant,
      note,
      occurred_at: occurredAt,
      confidence: 1,
      needs_clarification: false,
      raw_text: text.trim() || merchant || note || '手工录入',
    }
    setLoading(true)
    try {
      await applyOccurredAt({ ...draft, bucket, account }, occurredAt)
      setOverride(false)
      setStep('confirm')
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '审批失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }

  const canSubmit = useMemo(() => {
    if (!parse || !approval) return false
    if (approval.status === 'reject' && !override) return false
    return true
  }, [parse, approval, override])

  const onConfirm = async () => {
    if (!parse || !approval) return
    setLoading(true)
    try {
      await createTransaction({
        amount: parse.amount,
        currency: 'CNY',
        bucket: selectedBucket,
        account: selectedAccount,
        merchant: parse.merchant,
        note: parse.note,
        occurred_at: parse.occurred_at,
        raw_text: parse.raw_text,
        confidence: parse.confidence,
        source: step === 'manual' ? 'manual' : 'nl_ai',
        approval_status: approval.status,
        approval_reason: approval.reason,
        remaining_before: approval.remaining_before,
        override,
      })
      emitDataChanged()
      Taro.showToast({ title: '已记账', icon: 'success' })
      setTimeout(() => {
        Taro.switchTab({ url: '/pages/home/index' })
      }, 500)
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '提交失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }

  const onBucketChange = async (idx: number) => {
    if (!parse?.amount) return
    const bucket = bucketCodes[idx]
    setParse({ ...parse, bucket })
    try {
      await refreshApproval(
        parse.amount,
        bucket,
        parse.occurred_at,
        parse.merchant,
        parse.note,
      )
    } catch {
      /* keep previous approval */
    }
  }

  const onAccountChange = (idx: number) => {
    if (!parse) return
    setParse({ ...parse, account: accountCodes[idx] })
  }

  if (step === 'input') {
    return (
      <View className='page spend-nl'>
        <View className='card'>
          <Text className='section-title'>说点什么，我来解析并审批额度</Text>
          <Textarea
            className='textarea'
            value={text}
            maxlength={500}
            placeholder='昨天晚饭火锅 128，微信付的'
            onInput={(e) => setText(e.detail.value)}
          />
          <Text className='hint muted'>试试：今天滴滴 23 / 买书 59</Text>
          <Button className='primary-btn' loading={loading} onClick={() => onParse(false)}>
            AI 解析并审批
          </Button>
          <Button className='ghost-btn' loading={loading} onClick={() => onParse(true)}>
            快速规则解析（不调 LLM）
          </Button>
        </View>
      </View>
    )
  }

  if (step === 'manual') {
    return (
      <View className='page spend-nl'>
        <View className='card form'>
          <Text className='section-title'>手工录入</Text>
          <Text className='label'>金额</Text>
          <Input
            className='input'
            type='digit'
            placeholder='请输入金额'
            value={manualAmount}
            adjustPosition
            onInput={(e) => setManualAmount(e.detail.value)}
          />
          <Text className='label'>商户 / 关键词</Text>
          <Input
            className='input'
            placeholder='如：沙县、滴滴、京东'
            value={manualMerchant}
            maxlength={80}
            adjustPosition
            onInput={(e) => setManualMerchant(e.detail.value)}
          />
          <Text className='label'>备注</Text>
          <Textarea
            className='textarea textarea-sm'
            placeholder='补充说明（可选）'
            value={manualNote}
            maxlength={200}
            adjustPosition
            onInput={(e) => setManualNote(e.detail.value)}
          />
          <Text className='label'>预算仓</Text>
          <Picker
            mode='selector'
            range={buckets.map((b) => b.label)}
            value={manualBucketIdx}
            onChange={(e) => setManualBucketIdx(Number(e.detail.value))}
          >
            <View className='picker'>
              {buckets[manualBucketIdx]?.label || '日常吃喝'}
            </View>
          </Picker>
          <Text className='label'>支付账户</Text>
          <Picker
            mode='selector'
            range={accounts.map((a) => a.label)}
            value={manualAccountIdx}
            onChange={(e) => setManualAccountIdx(Number(e.detail.value))}
          >
            <View className='picker'>
              {accounts[manualAccountIdx]?.label || '微信'}
            </View>
          </Picker>
          <Text className='label'>消费日期</Text>
          <Picker
            mode='date'
            value={manualOccurredDate}
            onChange={(e) => setManualOccurredDate(String(e.detail.value))}
          >
            <View className='picker'>{manualOccurredDate}</View>
          </Picker>
          <View className='chip-row'>
            {[
              ['今天', todayDateString()],
              ['昨天', shiftDate(todayDateString(), -1)],
              ['前天', shiftDate(todayDateString(), -2)],
            ].map(([label, date]) => (
              <View
                key={label}
                className='chip'
                onClick={() => setManualOccurredDate(date)}
              >
                {label}
              </View>
            ))}
          </View>
          <Text className='label'>消费时间</Text>
          <Picker
            mode='time'
            value={manualOccurredTime}
            onChange={(e) => setManualOccurredTime(String(e.detail.value))}
          >
            <View className='picker'>{manualOccurredTime}</View>
          </Picker>
          <View className='chip-row'>
            {TIME_QUICK.map((t) => (
              <View key={t} className='chip' onClick={() => setManualOccurredTime(t)}>
                {t}
              </View>
            ))}
          </View>
          <Button className='primary-btn' loading={loading} onClick={onManualSubmit}>
            计算审批
          </Button>
          <Button className='ghost-btn' onClick={() => setStep('input')}>
            返回
          </Button>
        </View>
      </View>
    )
  }

  return (
    <View className='page spend-nl'>
      <View className='card'>
        <Text className='section-title'>确认消费</Text>
        <View className='amount-row'>
          <Text className='amount'>¥{parse?.amount?.toFixed(2)}</Text>
          <Text className='confidence'>置信度 {(parse?.confidence || 0).toFixed(2)}</Text>
        </View>

        <Text className='label'>消费时间</Text>
        <Text className='meta'>
          {parse?.occurred_at ? formatOccurredAtLabel(parse.occurred_at) : '—'}
        </Text>
        <Picker
          mode='date'
          value={manualOccurredDate}
          onChange={(e) => {
            const date = String(e.detail.value)
            void updateOccurred(partsToOccurredAt(date, manualOccurredTime))
          }}
        >
          <View className='picker-row'>日期：{manualOccurredDate}</View>
        </Picker>
        <Picker
          mode='time'
          value={manualOccurredTime}
          onChange={(e) => {
            const time = String(e.detail.value)
            void updateOccurred(partsToOccurredAt(manualOccurredDate, time))
          }}
        >
          <View className='picker-row'>时刻：{manualOccurredTime}</View>
        </Picker>
        <View className='chip-row'>
          {TIME_QUICK.map((t) => (
            <View
              key={t}
              className='chip'
              onClick={() =>
                void updateOccurred(partsToOccurredAt(manualOccurredDate, t))
              }
            >
              {t}
            </View>
          ))}
        </View>

        <Picker
          mode='selector'
          range={buckets.map((b) => b.label)}
          value={Math.max(0, bucketCodes.indexOf(selectedBucket))}
          onChange={(e) => onBucketChange(Number(e.detail.value))}
        >
          <View className='picker-row'>预算仓：{buckets.find((b) => b.code === selectedBucket)?.label}</View>
        </Picker>
        <Picker
          mode='selector'
          range={accounts.map((a) => a.label)}
          value={Math.max(0, accountCodes.indexOf(selectedAccount))}
          onChange={(e) => onAccountChange(Number(e.detail.value))}
        >
          <View className='picker-row'>账户：{accounts.find((a) => a.code === selectedAccount)?.label}</View>
        </Picker>
        <Text className='label'>商户 / 关键词</Text>
        <Input
          className='input'
          placeholder='商户或关键词'
          value={parse?.merchant || ''}
          maxlength={80}
          adjustPosition
          onInput={(e) => parse && setParse({ ...parse, merchant: e.detail.value || null })}
        />
        <Text className='label'>备注</Text>
        <Textarea
          className='textarea textarea-sm'
          placeholder='备注（可选）'
          value={parse?.note || ''}
          maxlength={200}
          adjustPosition
          onInput={(e) => parse && setParse({ ...parse, note: e.detail.value || null })}
        />
        <Text className='meta muted'>原文：{parse?.raw_text}</Text>

        {approval ? <ApprovalBanner approval={approval} /> : null}

        {approval?.status === 'reject' ? (
          <View className='override-row'>
            <Checkbox
              checked={override}
              onClick={() => setOverride(!override)}
            />
            <Text className='override-text'>仍要记录（将标记为超支入库）</Text>
          </View>
        ) : null}

        <Button
          className='primary-btn'
          loading={loading}
          disabled={!canSubmit}
          onClick={onConfirm}
        >
          确认记录
          {approval ? `（${APPROVAL_LABELS[approval.status as ApprovalStatus]}）` : ''}
        </Button>
        <Button className='ghost-btn' onClick={() => setStep('input')}>
          取消
        </Button>
      </View>
    </View>
  )
}
