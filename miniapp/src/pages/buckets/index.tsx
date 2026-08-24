import { useCallback, useRef, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import BucketProgress from '@/components/BucketProgress'
import AuthTabPage from '@/components/AuthTabPage'
import { useTabRefresh } from '@/hooks/useTabRefresh'
import { currentMonth, formatMoney } from '@/services/api'
import { fetchBucketSnapshot } from '@/services/finpilot'
import type { BucketSnapshot } from '@/types/api'

import './index.scss'

export default function BucketsPage() {
  const [snapshot, setSnapshot] = useState<BucketSnapshot | null>(null)
  const [loading, setLoading] = useState(true)
  const hasData = useRef(false)

  const load = useCallback(async () => {
    if (!hasData.current) setLoading(true)
    try {
      const data = await fetchBucketSnapshot(currentMonth())
      setSnapshot(data)
      hasData.current = true
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '加载失败',
        icon: 'none',
      })
    } finally {
      setLoading(false)
    }
  }, [])

  useTabRefresh(load)

  const goAllocate = () => {
    Taro.navigateTo({ url: '/pages/income/allocate/index' })
  }

  const goManage = () => {
    Taro.navigateTo({ url: '/pages/buckets/edit/index' })
  }

  if (loading && !snapshot) {
    return (
      <AuthTabPage className='page buckets'>
        <Text className='muted'>加载中…</Text>
      </AuthTabPage>
    )
  }

  return (
    <AuthTabPage className='page buckets'>
      <View className='card summary'>
        <Text className='section-title'>预算仓 · {snapshot?.month || currentMonth()}</Text>
        <Text className='line'>本月收入合计 {formatMoney(snapshot?.income_total || 0)}</Text>
        <Text className='line'>已分配 {formatMoney(snapshot?.allocated_total || 0)}</Text>
        <Text className={`balance ${snapshot?.zero_based_balanced ? 'ok' : 'bad'}`}>
          零基状态 {snapshot?.zero_based_balanced ? '已平衡 ✓' : '未平衡'}
        </Text>
        <View className='primary-btn' onClick={goAllocate}>
          {snapshot?.income_total ? '修改本月分仓' : '登记收入并分仓'}
        </View>
        <View className='ghost-btn' onClick={goManage}>
          管理仓种类
        </View>
      </View>

      <View className='card'>
        {snapshot?.buckets?.map((b) => (
          <BucketProgress key={b.bucket} bucket={b} />
        ))}
      </View>
    </AuthTabPage>
  )
}
