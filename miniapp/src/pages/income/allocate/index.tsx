import { useEffect, useMemo, useState } from 'react'
import { Input, Picker, Text, View } from '@tarojs/components'
import Taro, { useRouter } from '@tarojs/taro'

import { currentMonth, formatMoney } from '@/services/api'
import {
  createIncome,
  fetchEnums,
  listIncomes,
  updateIncome,
} from '@/services/finpilot'
import type { AccountCode, EnumItem } from '@/types/api'

import './index.scss'

type Mode = 'amount' | 'pct'

const DEFAULT_AMOUNTS: Record<string, string> = {
  daily_food: '3000',
  entertainment: '1000',
  shopping: '1500',
  education: '500',
  savings: '4000',
}

function round2(n: number) {
  return Math.round(n * 100) / 100
}

export default function IncomeAllocatePage() {
  const router = useRouter()
  const [amount, setAmount] = useState('10000')
  const [note, setNote] = useState('本月收入')
  const [accountIdx, setAccountIdx] = useState(2)
  const [accounts, setAccounts] = useState<EnumItem[]>([])
  const [buckets, setBuckets] = useState<EnumItem[]>([])
  const [allocations, setAllocations] = useState<Record<string, string>>({})
  const [pcts, setPcts] = useState<Record<string, string>>({})
  const [mode, setMode] = useState<Mode>('amount')
  const [incomeId, setIncomeId] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [booting, setBooting] = useState(true)

  const month = currentMonth()
  const occurredAt = `${month}-01T09:00:00+08:00`
  const incomeAmount = Number(amount) || 0

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const enums = await fetchEnums()
        if (cancelled) return
        setAccounts(enums.accounts)
        setBuckets(enums.buckets)

        const bankIdx = enums.accounts.findIndex((a) => a.code === 'bank')
        if (bankIdx >= 0) setAccountIdx(bankIdx)

        let existing = null as Awaited<ReturnType<typeof listIncomes>>['items'][0] | null
        try {
          const incomes = await listIncomes(month)
          existing = incomes.items?.[0] || null
        } catch {
          // incomes optional for first-time allocate
        }

        const initAmt: Record<string, string> = {}
        const initPct: Record<string, string> = {}

        if (existing) {
          setIncomeId(existing.id)
          setAmount(String(existing.amount))
          setNote(existing.note || '本月收入')
          const aIdx = enums.accounts.findIndex((a) => a.code === existing.account)
          if (aIdx >= 0) setAccountIdx(aIdx)
          const map = Object.fromEntries(
            existing.allocations.map((a) => [a.bucket, a.amount]),
          )
          enums.buckets.forEach((b) => {
            const yuan = map[b.code] ?? 0
            initAmt[b.code] = String(yuan)
            initPct[b.code] =
              existing.amount > 0
                ? String(round2((yuan / existing.amount) * 100))
                : '0'
          })
        } else {
          enums.buckets.forEach((b) => {
            initAmt[b.code] = DEFAULT_AMOUNTS[b.code] || '0'
            const n = Number(initAmt[b.code]) || 0
            initPct[b.code] = String(round2((n / 10000) * 100))
          })
        }

        const recoRaw = router.params.reco
        const modeParam = router.params.mode
        if (recoRaw) {
          try {
            const reco = JSON.parse(decodeURIComponent(recoRaw)) as Array<{
              bucket: string
              pct: number
            }>
            const base = existing?.amount || Number(amount) || 10000
            reco.forEach((r) => {
              initPct[r.bucket] = String(round2(r.pct))
              initAmt[r.bucket] = String(round2((base * r.pct) / 100))
            })
            if (modeParam === 'pct') setMode('pct')
          } catch {
            /* ignore bad reco */
          }
        }

        setAllocations(initAmt)
        setPcts(initPct)
      } catch (err) {
        Taro.showToast({
          title: err instanceof Error ? err.message : '加载失败',
          icon: 'none',
        })
      } finally {
        if (!cancelled) setBooting(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [month, router.params.reco, router.params.mode])

  const amountFromPct = useMemo(() => {
    const out: Record<string, number> = {}
    buckets.forEach((b) => {
      out[b.code] = round2((incomeAmount * (Number(pcts[b.code]) || 0)) / 100)
    })
    return out
  }, [buckets, pcts, incomeAmount])

  const allocatedTotal = useMemo(() => {
    if (mode === 'pct') {
      return round2(buckets.reduce((s, b) => s + (amountFromPct[b.code] || 0), 0))
    }
    return round2(
      buckets.reduce((sum, b) => sum + (Number(allocations[b.code]) || 0), 0),
    )
  }, [mode, buckets, allocations, amountFromPct])

  const pctTotal = useMemo(
    () => round2(buckets.reduce((s, b) => s + (Number(pcts[b.code]) || 0), 0)),
    [buckets, pcts],
  )

  const delta = round2(allocatedTotal - incomeAmount)
  const balanced =
    incomeAmount > 0 &&
    Math.abs(delta) < 0.02 &&
    (mode === 'amount' || Math.abs(pctTotal - 100) < 0.05)

  const syncPctFromAmount = (nextAlloc: Record<string, string>, income: number) => {
    const next: Record<string, string> = {}
    Object.keys(nextAlloc).forEach((code) => {
      const yuan = Number(nextAlloc[code]) || 0
      next[code] = income > 0 ? String(round2((yuan / income) * 100)) : '0'
    })
    setPcts(next)
  }

  const syncAmountFromPct = (nextPct: Record<string, string>, income: number) => {
    const next: Record<string, string> = {}
    Object.keys(nextPct).forEach((code) => {
      next[code] = String(round2((income * (Number(nextPct[code]) || 0)) / 100))
    })
    setAllocations(next)
  }

  const onEqualSplit = () => {
    if (!buckets.length) return
    const n = buckets.length
    if (mode === 'pct') {
      const base = round2(100 / n)
      const next: Record<string, string> = {}
      buckets.forEach((b, i) => {
        next[b.code] = i === n - 1 ? String(round2(100 - base * (n - 1))) : String(base)
      })
      setPcts(next)
      syncAmountFromPct(next, incomeAmount)
    } else {
      const base = round2(incomeAmount / n)
      const next: Record<string, string> = {}
      buckets.forEach((b, i) => {
        next[b.code] =
          i === n - 1 ? String(round2(incomeAmount - base * (n - 1))) : String(base)
      })
      setAllocations(next)
      syncPctFromAmount(next, incomeAmount)
    }
  }

  const onSave = async () => {
    if (!balanced) {
      Taro.showToast({
        title: mode === 'pct' ? '百分比须合计 100% 且等于收入' : '分仓合计须等于收入',
        icon: 'none',
      })
      return
    }
    const payloadAlloc = buckets.map((b) => ({
      bucket: b.code,
      amount:
        mode === 'pct'
          ? amountFromPct[b.code] || 0
          : Number(allocations[b.code]) || 0,
    }))
    // Fix cent rounding: adjust last bucket so sum matches income
    const sum = round2(payloadAlloc.reduce((s, a) => s + a.amount, 0))
    const drift = round2(incomeAmount - sum)
    if (payloadAlloc.length && Math.abs(drift) >= 0.01) {
      payloadAlloc[payloadAlloc.length - 1].amount = round2(
        payloadAlloc[payloadAlloc.length - 1].amount + drift,
      )
    }

    setLoading(true)
    try {
      const body = {
        amount: incomeAmount,
        currency: 'CNY' as const,
        account: (accounts[accountIdx]?.code || 'bank') as AccountCode,
        occurred_at: occurredAt,
        note,
        allocations: payloadAlloc,
      }
      if (incomeId) {
        await updateIncome(incomeId, body)
      } else {
        await createIncome(body)
      }
      Taro.showToast({ title: incomeId ? '分仓已更新' : '分仓已保存', icon: 'success' })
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

  if (booting) {
    return (
      <View className='page allocate'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  return (
    <View className='page allocate'>
      <View className='card'>
        <Text className='section-title'>
          {incomeId ? '修改本月分仓' : '登记收入并分仓'} · {month}
        </Text>
        <Text className='label'>收入金额（元）</Text>
        <Input
          className='field'
          type='digit'
          value={amount}
          placeholder='例如 10000'
          onInput={(e) => {
            const v = e.detail.value
            setAmount(v)
            const income = Number(v) || 0
            if (mode === 'pct') syncAmountFromPct(pcts, income)
            else syncPctFromAmount(allocations, income)
          }}
        />
        <Text className='label'>入账账户</Text>
        <Picker
          mode='selector'
          range={accounts.map((a) => a.label)}
          value={accountIdx}
          onChange={(e) => setAccountIdx(Number(e.detail.value))}
        >
          <View className='picker-row'>
            {accounts[accountIdx]?.label || '请选择账户'} ›
          </View>
        </Picker>
        <Text className='label'>备注</Text>
        <Input
          className='field'
          placeholder='例如 本月工资'
          value={note}
          onInput={(e) => setNote(e.detail.value)}
        />
      </View>

      <View className='card'>
        <View className='section-head'>
          <Text className='section-title'>分配到预算仓</Text>
          <Text className='link' onClick={onEqualSplit}>
            均分
          </Text>
        </View>
        <View className='mode-tabs'>
          <View
            className={`mode-tab ${mode === 'amount' ? 'active' : ''}`}
            onClick={() => {
              setMode('amount')
              syncPctFromAmount(allocations, incomeAmount)
            }}
          >
            按金额
          </View>
          <View
            className={`mode-tab ${mode === 'pct' ? 'active' : ''}`}
            onClick={() => {
              setMode('pct')
              syncAmountFromPct(pcts, incomeAmount)
            }}
          >
            按百分比
          </View>
        </View>

        {buckets.length ? (
          buckets.map((b) => (
            <View className={`alloc-row ${mode === 'pct' ? 'pct-mode' : ''}`} key={b.code}>
              <View className='alloc-top'>
                <Text className='alloc-label'>{b.label}</Text>
                {mode === 'pct' ? (
                  <Text className='pct-yuan'>
                    ≈{formatMoney(amountFromPct[b.code] || 0)}
                  </Text>
                ) : null}
              </View>
              {mode === 'amount' ? (
                <Input
                  className='alloc-input'
                  type='digit'
                  value={allocations[b.code] || ''}
                  placeholder='金额'
                  onInput={(e) => {
                    const next = { ...allocations, [b.code]: e.detail.value }
                    setAllocations(next)
                    syncPctFromAmount(next, incomeAmount)
                  }}
                />
              ) : (
                <View className='pct-wrap'>
                  <Input
                    className='pct-input'
                    type='digit'
                    value={pcts[b.code] || ''}
                    placeholder='0'
                    onInput={(e) => {
                      const next = { ...pcts, [b.code]: e.detail.value }
                      setPcts(next)
                      syncAmountFromPct(next, incomeAmount)
                    }}
                  />
                  <Text className='pct-suffix'>%</Text>
                </View>
              )}
            </View>
          ))
        ) : (
          <Text className='empty'>暂无预算仓，请先在「管理仓种类」中创建</Text>
        )}

        <View className={`delta ${balanced ? 'ok' : 'bad'}`}>
          {mode === 'pct' ? (
            <>
              占比合计 {pctTotal.toFixed(1)}% · 折合{' '}
              {formatMoney(allocatedTotal)} / {formatMoney(incomeAmount)}
            </>
          ) : (
            <>
              已分配 {formatMoney(allocatedTotal)} / {formatMoney(incomeAmount)}
              {balanced
                ? ' · 差额 0'
                : ` · 差额 ${delta > 0 ? '+' : ''}${delta.toFixed(2)}`}
            </>
          )}
        </View>
        <View
          className={`primary-btn ${!balanced || loading ? 'disabled' : ''}`}
          onClick={() => {
            if (!loading && balanced) onSave()
          }}
        >
          {loading ? '保存中…' : incomeId ? '更新分仓' : '保存分仓'}
        </View>
      </View>
    </View>
  )
}
