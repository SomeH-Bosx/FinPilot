import { Text, View } from '@tarojs/components'

import { BUCKET_COLORS, BUCKET_STATUS_LABELS } from '@/config'
import type { BucketRow } from '@/types/api'

import './index.scss'

interface Props {
  bucket: BucketRow
  compact?: boolean
}

export default function BucketProgress({ bucket, compact = false }: Props) {
  const pct = Math.min(bucket.ratio * 100, 100)
  const color = BUCKET_COLORS[bucket.bucket] || '#2f54eb'

  return (
    <View className={`bucket-progress ${compact ? 'compact' : ''}`}>
      <View className='row'>
        <Text className='label'>{bucket.label}</Text>
        <Text className='meta'>
          {compact
            ? `剩 ¥${bucket.remaining.toFixed(0)}`
            : `¥${bucket.spent.toFixed(0)} / ¥${bucket.limit.toFixed(0)}`}
        </Text>
      </View>
      <View className='bar-track'>
        <View
          className='bar-fill'
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </View>
      {!compact && (
        <View className='row footer'>
          <Text className='status'>{BUCKET_STATUS_LABELS[bucket.status] || bucket.status}</Text>
          <Text className='remaining'>剩余 ¥{bucket.remaining.toFixed(2)}</Text>
        </View>
      )}
    </View>
  )
}
