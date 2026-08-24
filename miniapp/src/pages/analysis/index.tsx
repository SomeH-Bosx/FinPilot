import { useCallback, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'

import BucketProgress from '@/components/BucketProgress'
import { currentMonth, formatMoney } from '@/services/api'
import { fetchMonthlyAnalysis, refreshMonthlyAnalysis } from '@/services/finpilot'
import type { MonthlyAnalysisResponse } from '@/types/api'

import './index.scss'

export default function AnalysisPage() {
  const [data, setData] = useState<MonthlyAnalysisResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [loadError, setLoadError] = useState(false)

  const load = useCallback(async (refresh = false) => {
    if (refresh) setRefreshing(true)
    else setLoading(true)
    setLoadError(false)
    try {
      const res = refresh
        ? await refreshMonthlyAnalysis(currentMonth())
        : await fetchMonthlyAnalysis(currentMonth())
      setData(res)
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

  useDidShow(() => {
    load()
  })

  const goAllocate = () => {
    Taro.navigateTo({ url: '/pages/income/allocate/index' })
  }

  if (loading && !data) {
    return (
      <View className='page analysis'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  if (!data && loadError) {
    return (
      <View className='page analysis'>
        <View className='card'>
          <Text className='section-title'>月度预算分析</Text>
          <Text className='muted empty-hint'>
            分析加载失败。请确认后端已启动（http://127.0.0.1:8000），并勾选不校验合法域名后重试。
          </Text>
          <View className='primary-btn' onClick={() => load(false)}>
            重试
          </View>
        </View>
      </View>
    )
  }

  if (data?.empty_state === 'no_income') {
    return (
      <View className='page analysis'>
        <View className='card'>
          <Text className='section-title'>月度预算分析</Text>
          <Text className='muted empty-hint'>
            本月尚未登记收入。零基预算需要先分仓，才能做有意义的分析。
          </Text>
          <View className='primary-btn' onClick={goAllocate}>
            去登记收入并分仓
          </View>
        </View>
      </View>
    )
  }

  if (!data) {
    return null
  }

  const stats = data.stats
  const analysis = data.analysis
  const counts = stats?.approval_counts

  return (
    <View className='page analysis'>
      <View className='card'>
        <Text className='section-title'>月度预算分析 · {data.month}</Text>
        <Text className='line'>
          零基：收入 {formatMoney(stats.income_total)} = 分配{' '}
          {formatMoney(stats.allocated_total)}
        </Text>
        <Text className='line'>本月支出 {formatMoney(stats.expense_total)}</Text>
      </View>

      <View className='card'>
        <Text className='section-title'>仓健康</Text>
        {stats.buckets.map((b) => (
          <BucketProgress
            key={b.bucket}
            bucket={{
              ...b,
              remaining: b.limit - b.spent,
            }}
          />
        ))}
      </View>

      {counts ? (
        <View className='card'>
          <Text className='section-title'>审批统计</Text>
          <Text className='line'>
            通过 {counts.approve} · 预警 {counts.warn} · 拒绝 {counts.reject} ·
            强制入库 {counts.override}
          </Text>
        </View>
      ) : null}

      {analysis ? (
        <>
          <View className='card'>
            <Text className='section-title'>分析摘要</Text>
            <Text className='summary-text'>{analysis.summary}</Text>
            <View className='tags'>
              {analysis.bucket_tags.map((t) => (
                <Text className='tag' key={`${t.bucket}-${t.tag}`}>
                  {t.tag}
                </Text>
              ))}
            </View>
          </View>

          <View className='card'>
            <Text className='section-title'>下月可执行结论（3）</Text>
            {analysis.actions
              .sort((a, b) => a.priority - b.priority)
              .map((action) => (
                <View className='action-card' key={action.priority}>
                  <Text className='action-title'>
                    {action.priority}. {action.title}
                  </Text>
                  <Text className='action-body'>{action.body}</Text>
                </View>
              ))}
          </View>
        </>
      ) : null}

      <View
        className='ghost-btn'
        onClick={() => {
          if (!refreshing) load(true)
        }}
      >
        {refreshing ? '刷新中…' : '刷新分析'}
      </View>
      {data.meta?.from_cache ? (
        <Text className='meta muted'>来自缓存 · {data.meta.generated_at}</Text>
      ) : (
        <Text className='meta muted'>
          {data.meta?.provider === 'template'
            ? '规则模板文案（本地 Ollama 默认）'
            : `模型 · ${data.meta?.provider}/${data.meta?.model}`}
        </Text>
      )}
    </View>
  )
}
