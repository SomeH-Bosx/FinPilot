import { useCallback, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro, { useDidShow, useRouter } from '@tarojs/taro'

import BucketProgress from '@/components/BucketProgress'
import { formatMoney } from '@/services/api'
import { fetchMonthlyAnalysis } from '@/services/finpilot'
import type { MonthlyAnalysisResponse } from '@/types/api'

import './index.scss'

export default function AnalysisDetailPage() {
  const router = useRouter()
  const bucket = decodeURIComponent(router.params.bucket || '')
  const month = router.params.month || ''

  const [data, setData] = useState<MonthlyAnalysisResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    if (!month || !bucket) {
      setLoading(false)
      return
    }
    setLoading(true)
    try {
      const res = await fetchMonthlyAnalysis(month)
      setData(res)
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '加载失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }, [month, bucket])

  useDidShow(() => {
    load()
  })

  if (loading) {
    return (
      <View className='page analysis-detail'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  if (!data || !bucket) {
    return (
      <View className='page analysis-detail'>
        <View className='card'>
          <Text className='muted'>未找到该仓分析</Text>
        </View>
      </View>
    )
  }

  const row = data.stats.buckets.find((b) => b.bucket === bucket)
  const reco = data.analysis?.recommended_allocations?.find((r) => r.bucket === bucket)
  const tag = data.analysis?.bucket_tags?.find((t) => t.bucket === bucket)
  const actions = (data.analysis?.actions || [])
    .filter((a) => a.bucket === bucket)
    .sort((a, b) => a.priority - b.priority)
  const fallbackActions = (data.analysis?.actions || [])
    .slice()
    .sort((a, b) => a.priority - b.priority)
    .slice(0, 2)

  const showActions = actions.length ? actions : fallbackActions

  return (
    <View className='page analysis-detail'>
      <View className='card'>
        <Text className='section-title'>
          {row?.label || bucket}
          {tag ? ` · ${tag.tag}` : ''}
        </Text>
        <Text className='muted line'>月份 {data.month}</Text>
        {row ? (
          <BucketProgress
            bucket={{
              ...row,
              remaining: row.limit - row.spent,
            }}
          />
        ) : (
          <Text className='muted'>暂无该仓进度数据</Text>
        )}
      </View>

      {reco ? (
        <View className='card'>
          <Text className='section-title'>下月分仓推荐</Text>
          <View className='reco-grid'>
            <View className='reco-cell'>
              <Text className='reco-k'>消费占比</Text>
              <Text className='reco-v'>{reco.spend_share_pct.toFixed(0)}%</Text>
            </View>
            <View className='reco-cell'>
              <Text className='reco-k'>建议占比</Text>
              <Text className='reco-v accent'>{reco.pct.toFixed(0)}%</Text>
            </View>
            <View className='reco-cell'>
              <Text className='reco-k'>建议金额</Text>
              <Text className='reco-v'>{formatMoney(reco.amount_hint)}</Text>
            </View>
          </View>
          <Text className='rationale'>{reco.rationale}</Text>
          <Text className='muted tip'>
            下月推荐已汇总在分析首页底部预览，不会改动本月分仓。
          </Text>
        </View>
      ) : (
        <View className='card'>
          <Text className='section-title'>下月分仓推荐</Text>
          <Text className='muted'>暂无推荐，请先刷新分析</Text>
        </View>
      )}

      <View className='card'>
        <Text className='section-title'>可执行建议</Text>
        {showActions.length ? (
          showActions.map((action) => (
            <View className='action-card' key={`${action.priority}-${action.title}`}>
              <Text className='action-title'>
                {action.priority}. {action.title}
              </Text>
              <Text className='action-body'>{action.body}</Text>
            </View>
          ))
        ) : (
          <Text className='muted'>暂无针对该仓的专项建议</Text>
        )}
      </View>
    </View>
  )
}
